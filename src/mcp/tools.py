"""
MCP tool handlers for Personal AI Assistant.

Implements vault operation tools for Claude integration via MCP.
"""

from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from ..utils.config import get_vault_path
from ..utils.logging_config import get_logger
from ..utils.vault import (
    get_pending_approvals,
    get_vault_state,
    move_task_to_done,
    parse_task_file,
    update_dashboard,
    update_task_status,
)

logger = get_logger("mcp_tools")


class MCPError(Exception):
    """MCP tool error with code."""

    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(f"{code}: {message}")


# ============================================================================
# Tool Implementations
# ============================================================================


def list_tasks(
    folder: str = "Needs_Action",
    status_filter: str = "all",
    limit: int = 50,
    vault_path: Optional[Path] = None,
) -> dict[str, Any]:
    """
    List all tasks in a specified vault folder.

    Args:
        folder: Folder to list tasks from (Inbox, Needs_Action, Done, Pending_Approval).
        status_filter: Filter by status (pending, in_progress, done, error, all).
        limit: Maximum number of tasks to return (1-100).

    Returns:
        Dictionary with tasks list and metadata.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    valid_folders = ["Inbox", "Needs_Action", "Done", "Pending_Approval"]
    if folder not in valid_folders:
        raise MCPError("InvalidFolder", f"Invalid folder: {folder}. Must be one of: {valid_folders}")

    folder_path = vault_path / folder
    if not folder_path.exists():
        return {"tasks": [], "total_count": 0, "folder": folder}

    tasks = []
    task_files = sorted(folder_path.glob("task-*.md"), key=lambda f: f.stat().st_mtime, reverse=True)

    # Also include approval files in Pending_Approval
    if folder == "Pending_Approval":
        task_files.extend(sorted(folder_path.glob("approval-*.md"), key=lambda f: f.stat().st_mtime, reverse=True))

    for task_file in task_files[:limit]:
        try:
            task_data = parse_task_file(task_file)
            metadata = task_data.get("metadata", {})

            # Apply status filter
            task_status = metadata.get("status", "pending")
            if status_filter != "all" and task_status != status_filter:
                continue

            tasks.append({
                "id": metadata.get("id", task_file.stem),
                "source": metadata.get("source", ""),
                "source_type": metadata.get("source_type", "unknown"),
                "status": task_status,
                "created_at": metadata.get("created_at", ""),
                "requires_approval": metadata.get("requires_approval", False),
            })
        except Exception as e:
            logger.warning(f"Failed to parse task file {task_file}: {e}")
            continue

    return {
        "tasks": tasks,
        "total_count": len(tasks),
        "folder": folder,
    }


def read_task(
    task_id: str,
    vault_path: Optional[Path] = None,
) -> dict[str, Any]:
    """
    Read full task content including YAML frontmatter and body.

    Args:
        task_id: Task identifier.

    Returns:
        Dictionary with task metadata, body, and file path.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    # Validate task ID format
    if not task_id.startswith(("task-", "approval-")):
        raise MCPError("InvalidTaskId", f"Invalid task ID format: {task_id}")

    # Search for task in all folders
    folders = ["Inbox", "Needs_Action", "Done", "Pending_Approval"]
    task_file = None
    task_folder = None

    for folder in folders:
        candidate = vault_path / folder / f"{task_id}.md"
        if candidate.exists():
            task_file = candidate
            task_folder = folder
            break

    if not task_file:
        raise MCPError("TaskNotFound", f"Task not found: {task_id}")

    try:
        task_data = parse_task_file(task_file)
        return {
            "id": task_id,
            "metadata": task_data.get("metadata", {}),
            "body": task_data.get("body", ""),
            "file_path": str(task_file),
            "folder": task_folder,
        }
    except Exception as e:
        raise MCPError("VaultAccessError", f"Failed to read task: {e}")


def update_task(
    task_id: str,
    updates: dict[str, Any],
    append_body: Optional[str] = None,
    vault_path: Optional[Path] = None,
) -> dict[str, Any]:
    """
    Update task fields (status, result_summary, etc).

    Args:
        task_id: Task identifier.
        updates: Dictionary of fields to update.
        append_body: Content to append to task body.

    Returns:
        Dictionary with success status and updated fields.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    # Validate task ID
    if not task_id.startswith(("task-", "approval-")):
        raise MCPError("InvalidTaskId", f"Invalid task ID format: {task_id}")

    # Find task file
    folders = ["Inbox", "Needs_Action", "Done", "Pending_Approval"]
    task_file = None

    for folder in folders:
        candidate = vault_path / folder / f"{task_id}.md"
        if candidate.exists():
            task_file = candidate
            break

    if not task_file:
        raise MCPError("TaskNotFound", f"Task not found: {task_id}")

    # Validate updates - cannot update immutable fields
    immutable = ["id", "source", "created_at"]
    for field in immutable:
        if field in updates:
            raise MCPError("InvalidUpdate", f"Cannot update immutable field: {field}")

    # Validate status
    valid_statuses = ["pending", "in_progress", "done", "error"]
    if "status" in updates and updates["status"] not in valid_statuses:
        raise MCPError("InvalidStatus", f"Invalid status: {updates['status']}")

    try:
        # Update task
        update_task_status(
            task_file,
            status=updates.get("status"),
            result_summary=updates.get("result_summary"),
            error_message=updates.get("error_message"),
            skill_used=updates.get("skill_used"),
        )

        # Append to body if requested
        if append_body:
            with open(task_file, "a") as f:
                f.write(f"\n\n{append_body}")

        updated_fields = list(updates.keys())
        if append_body:
            updated_fields.append("body")

        return {
            "success": True,
            "task_id": task_id,
            "updated_fields": updated_fields,
        }
    except Exception as e:
        raise MCPError("VaultAccessError", f"Failed to update task: {e}")


def move_task(
    task_id: str,
    destination: str,
    vault_path: Optional[Path] = None,
) -> dict[str, Any]:
    """
    Move task to a different folder.

    Args:
        task_id: Task identifier.
        destination: Target folder.

    Returns:
        Dictionary with success status and paths.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    # Validate destination
    valid_folders = ["Inbox", "Needs_Action", "Done", "Pending_Approval"]
    if destination not in valid_folders:
        raise MCPError("InvalidFolder", f"Invalid destination: {destination}")

    # Find task file
    folders = ["Inbox", "Needs_Action", "Done", "Pending_Approval"]
    task_file = None
    from_folder = None

    for folder in folders:
        candidate = vault_path / folder / f"{task_id}.md"
        if candidate.exists():
            task_file = candidate
            from_folder = folder
            break

    if not task_file:
        raise MCPError("TaskNotFound", f"Task not found: {task_id}")

    if from_folder == destination:
        raise MCPError("MoveToSameFolder", f"Task already in {destination}")

    try:
        # Move file
        dest_path = vault_path / destination / task_file.name
        task_file.rename(dest_path)

        logger.info(f"Moved task {task_id} from {from_folder} to {destination}")

        return {
            "success": True,
            "task_id": task_id,
            "from_folder": from_folder,
            "to_folder": destination,
            "new_path": str(dest_path),
        }
    except Exception as e:
        raise MCPError("VaultAccessError", f"Failed to move task: {e}")


def tool_update_dashboard(
    vault_path: Optional[Path] = None,
) -> dict[str, Any]:
    """
    Refresh Dashboard.md with current vault state.

    Returns:
        Dictionary with success status and stats.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    try:
        update_dashboard(vault_path)
        state = get_vault_state(vault_path)

        return {
            "success": True,
            "stats": {
                "inbox_count": len(list((vault_path / "Inbox").glob("*.md"))) if (vault_path / "Inbox").exists() else 0,
                "needs_action_count": state["pending_count"],
                "done_count": state["done_count"],
                "pending_approval_count": len(get_pending_approvals(vault_path)),
            },
            "updated_at": datetime.now().isoformat(),
        }
    except Exception as e:
        raise MCPError("VaultAccessError", f"Failed to update dashboard: {e}")


def list_pending_approvals_tool(
    include_expired: bool = False,
    vault_path: Optional[Path] = None,
) -> dict[str, Any]:
    """
    List all pending approval requests.

    Args:
        include_expired: Include expired approvals.

    Returns:
        Dictionary with approvals list.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    try:
        approvals = get_pending_approvals(vault_path)

        if not include_expired:
            approvals = [a for a in approvals if a.get("status") == "pending"]

        return {
            "approvals": [
                {
                    "id": a.get("id", ""),
                    "action": a.get("action", ""),
                    "task_id": a.get("task_id", ""),
                    "created_at": a.get("created_at", ""),
                    "expires_at": a.get("expires_at", ""),
                    "risk_level": a.get("risk_level", "medium"),
                }
                for a in approvals
            ],
            "total_count": len(approvals),
        }
    except Exception as e:
        raise MCPError("VaultAccessError", f"Failed to list approvals: {e}")


def get_vault_state_tool(
    vault_path: Optional[Path] = None,
) -> dict[str, Any]:
    """
    Get overall vault statistics.

    Returns:
        Dictionary with vault state information.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    try:
        state = get_vault_state(vault_path)

        # Count files in each folder
        folders = {
            "Inbox": len(list((vault_path / "Inbox").glob("*.md"))) if (vault_path / "Inbox").exists() else 0,
            "Needs_Action": state["pending_count"],
            "Done": state["done_count"],
            "Pending_Approval": len(get_pending_approvals(vault_path)),
            "Plans": len(list((vault_path / "Plans").glob("*.md"))) if (vault_path / "Plans").exists() else 0,
        }

        # Watcher status (read from checkpoint files)
        watchers = {}
        watcher_state_dir = vault_path / "Logs" / "watcher-state"
        if watcher_state_dir.exists():
            for checkpoint in watcher_state_dir.glob("*.yaml"):
                try:
                    import yaml
                    with open(checkpoint) as f:
                        data = yaml.safe_load(f)
                        watchers[checkpoint.stem] = {
                            "status": data.get("status", "unknown"),
                            "last_event": data.get("last_poll", ""),
                        }
                except Exception:
                    watchers[checkpoint.stem] = {"status": "error", "last_event": ""}

        # Recent activity
        recent = [
            {
                "task_id": task.get("metadata", {}).get("id", ""),
                "action": task.get("metadata", {}).get("status", ""),
                "timestamp": task.get("metadata", {}).get("processed_at", task.get("metadata", {}).get("created_at", "")),
            }
            for task in state["recent_tasks"][:10]
        ]

        return {
            "folders": folders,
            "watchers": watchers,
            "recent_activity": recent,
        }
    except Exception as e:
        raise MCPError("VaultAccessError", f"Failed to get vault state: {e}")


# Tool registry for MCP server
TOOLS = {
    "list_tasks": {
        "function": list_tasks,
        "description": "List all tasks in a specified vault folder",
        "input_schema": {
            "type": "object",
            "properties": {
                "folder": {
                    "type": "string",
                    "enum": ["Inbox", "Needs_Action", "Done", "Pending_Approval"],
                    "default": "Needs_Action",
                    "description": "Folder to list tasks from",
                },
                "status_filter": {
                    "type": "string",
                    "enum": ["pending", "in_progress", "done", "error", "all"],
                    "default": "all",
                    "description": "Filter by task status",
                },
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 50,
                    "description": "Maximum number of tasks to return",
                },
            },
        },
    },
    "read_task": {
        "function": read_task,
        "description": "Read full task content including YAML frontmatter and body",
        "input_schema": {
            "type": "object",
            "required": ["task_id"],
            "properties": {
                "task_id": {
                    "type": "string",
                    "description": "Task identifier",
                },
            },
        },
    },
    "update_task": {
        "function": update_task,
        "description": "Update task fields (status, result_summary, etc)",
        "input_schema": {
            "type": "object",
            "required": ["task_id", "updates"],
            "properties": {
                "task_id": {
                    "type": "string",
                    "description": "Task identifier",
                },
                "updates": {
                    "type": "object",
                    "description": "Fields to update",
                    "properties": {
                        "status": {"type": "string", "enum": ["pending", "in_progress", "done", "error"]},
                        "result_summary": {"type": "string"},
                        "error_message": {"type": "string"},
                        "skill_used": {"type": "string"},
                    },
                },
                "append_body": {
                    "type": "string",
                    "description": "Content to append to task body",
                },
            },
        },
    },
    "move_task": {
        "function": move_task,
        "description": "Move task to a different folder",
        "input_schema": {
            "type": "object",
            "required": ["task_id", "destination"],
            "properties": {
                "task_id": {
                    "type": "string",
                    "description": "Task identifier",
                },
                "destination": {
                    "type": "string",
                    "enum": ["Inbox", "Needs_Action", "Done", "Pending_Approval"],
                    "description": "Target folder",
                },
            },
        },
    },
    "update_dashboard": {
        "function": tool_update_dashboard,
        "description": "Refresh Dashboard.md with current vault state",
        "input_schema": {
            "type": "object",
            "properties": {},
        },
    },
    "list_pending_approvals": {
        "function": list_pending_approvals_tool,
        "description": "List all pending approval requests",
        "input_schema": {
            "type": "object",
            "properties": {
                "include_expired": {
                    "type": "boolean",
                    "default": False,
                    "description": "Include expired approvals",
                },
            },
        },
    },
    "get_vault_state": {
        "function": get_vault_state_tool,
        "description": "Get overall vault statistics",
        "input_schema": {
            "type": "object",
            "properties": {},
        },
    },
}
