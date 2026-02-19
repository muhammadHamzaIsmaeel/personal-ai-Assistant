"""
Vault operations for Personal AI Assistant.

Provides functions for:
- Creating and managing vault folder structure
- Parsing and updating task files with YAML frontmatter
- Managing dashboard state
- Moving tasks between folders
"""

import hashlib
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional

import yaml

from .config import get_vault_path
from .logging_config import get_logger

logger = get_logger("vault")

# Required vault folders (Bronze Tier)
VAULT_FOLDERS = ["Inbox", "Needs_Action", "Done", "Skills", "Logs"]

# Silver Tier additional folders
SILVER_TIER_FOLDERS = [
    "Pending_Approval",
    "Plans",
    "Inbox/media",
    "Logs/audit",
    "Logs/watcher-state",
]

# Files to ignore when watching
IGNORE_PATTERNS = {".DS_Store", ".gitkeep", "Thumbs.db", "desktop.ini", ".obsidian"}


def ensure_vault_structure(vault_path: Optional[Path] = None) -> Path:
    """
    Ensure the vault has the required folder structure.

    Creates any missing folders: Inbox, Needs_Action, Done, Skills, Logs.

    Args:
        vault_path: Path to vault. Defaults to configured VAULT_PATH.

    Returns:
        Path to the vault directory.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    vault_path = Path(vault_path)

    # Create vault root if needed
    vault_path.mkdir(parents=True, exist_ok=True)
    logger.info(f"Vault path: {vault_path}")

    # Create required folders
    for folder in VAULT_FOLDERS:
        folder_path = vault_path / folder
        folder_path.mkdir(exist_ok=True)
        logger.debug(f"Ensured folder exists: {folder_path}")

    return vault_path


def ensure_silver_tier_structure(vault_path: Optional[Path] = None) -> Path:
    """
    Ensure the vault has Silver Tier folder structure.

    Creates folders: Pending_Approval, Plans, Inbox/media, Logs/audit, Logs/watcher-state.

    Args:
        vault_path: Path to vault. Defaults to configured VAULT_PATH.

    Returns:
        Path to the vault directory.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    vault_path = Path(vault_path)

    # Ensure base structure first
    ensure_vault_structure(vault_path)

    # Create Silver Tier folders
    for folder in SILVER_TIER_FOLDERS:
        folder_path = vault_path / folder
        folder_path.mkdir(parents=True, exist_ok=True)
        logger.debug(f"Ensured Silver Tier folder exists: {folder_path}")

    logger.info("Silver Tier vault structure initialized")
    return vault_path


def generate_task_id() -> str:
    """
    Generate a unique task ID.

    Format: task-YYYYMMDD-HHMMSS-XXXX
    where XXXX is a 4-character hash.

    Returns:
        Unique task ID string.
    """
    now = datetime.now()
    timestamp = now.strftime("%Y%m%d-%H%M%S")
    # Add microseconds for uniqueness
    hash_input = f"{timestamp}-{now.microsecond}".encode()
    hash_suffix = hashlib.md5(hash_input).hexdigest()[:4]
    return f"task-{timestamp}-{hash_suffix}"


def parse_task_file(file_path: Path) -> dict[str, Any]:
    """
    Parse a task file with YAML frontmatter.

    Args:
        file_path: Path to the task .md file.

    Returns:
        Dictionary with 'metadata' (YAML frontmatter) and 'body' (markdown content).
    """
    content = file_path.read_text(encoding="utf-8")

    if content.startswith("---"):
        parts = content.split("---", 2)
        if len(parts) >= 3:
            try:
                metadata = yaml.safe_load(parts[1]) or {}
            except yaml.YAMLError as e:
                logger.error(f"Failed to parse YAML in {file_path}: {e}")
                metadata = {}
            body = parts[2].strip()
            return {"metadata": metadata, "body": body}

    return {"metadata": {}, "body": content}


def write_task_file(
    file_path: Path,
    metadata: dict[str, Any],
    body: str,
) -> None:
    """
    Write a task file with YAML frontmatter.

    Args:
        file_path: Path to write the task file.
        metadata: Dictionary to serialize as YAML frontmatter.
        body: Markdown body content.
    """
    # Ensure parent directory exists
    file_path.parent.mkdir(parents=True, exist_ok=True)

    frontmatter = yaml.dump(metadata, default_flow_style=False, allow_unicode=True)
    content = f"---\n{frontmatter}---\n\n{body}"

    file_path.write_text(content, encoding="utf-8")
    logger.info(f"Wrote task file: {file_path}")


def create_task_file(
    metadata: dict[str, Any],
    body: str,
    vault_path: Optional[Path] = None,
    destination_folder: str = "Needs_Action",
) -> Path:
    """
    Create a new task file with provided metadata and body.

    Args:
        metadata: Task metadata dictionary. If 'id' not provided, one will be generated.
        body: Markdown body content.
        vault_path: Path to vault. Defaults to configured VAULT_PATH.
        destination_folder: Folder to create task in (default: Needs_Action).

    Returns:
        Path to the created task file.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    # Generate task ID if not provided
    if "id" not in metadata:
        metadata["id"] = generate_task_id()

    # Set timestamps if not provided
    now = datetime.now()
    if "created_at" not in metadata:
        metadata["created_at"] = now.isoformat(timespec="seconds")

    # Ensure default fields
    metadata.setdefault("status", "pending")
    metadata.setdefault("processed_at", None)
    metadata.setdefault("error_message", None)
    metadata.setdefault("result_summary", None)
    metadata.setdefault("skill_used", None)

    # Create file path
    task_file = vault_path / destination_folder / f"{metadata['id']}.md"

    # Write file
    write_task_file(task_file, metadata, body)

    return task_file


def create_task_from_file(
    source_file: Path,
    vault_path: Optional[Path] = None,
) -> Path:
    """
    Create a task file in Needs_Action for a detected file.

    Args:
        source_file: Path to the source file that triggered the task.
        vault_path: Path to vault. Defaults to configured VAULT_PATH.

    Returns:
        Path to the created task file.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    task_id = generate_task_id()
    task_file = vault_path / "Needs_Action" / f"{task_id}.md"

    # Get file info
    file_stat = source_file.stat()
    file_size = file_stat.st_size
    file_size_formatted = format_file_size(file_size)

    now = datetime.now()
    created_at = now.isoformat(timespec="seconds")

    metadata = {
        "id": task_id,
        "source": str(source_file.resolve()),
        "status": "pending",
        "created_at": created_at,
        "processed_at": None,
        "error_message": None,
        "result_summary": None,
        "skill_used": None,
    }

    body = f"""# Task: Process {source_file.name}

A new file was detected in the Inbox folder.

## File Details

- **Name**: {source_file.name}
- **Size**: {file_size_formatted}
- **Type**: {get_file_type(source_file)}
- **Detected**: {now.strftime("%Y-%m-%d %H:%M:%S")}

## Requested Action

Process this file according to applicable Agent Skills in `/personal-ai-assistant-vault/Skills/`.
"""

    write_task_file(task_file, metadata, body)
    return task_file


def format_file_size(size_bytes: int) -> str:
    """Format file size in human-readable format."""
    for unit in ["B", "KB", "MB", "GB"]:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.1f} TB"


def get_file_type(file_path: Path) -> str:
    """Get file type based on extension."""
    ext = file_path.suffix.lower()
    type_map = {
        ".txt": "text/plain",
        ".md": "text/markdown",
        ".pdf": "application/pdf",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".gif": "image/gif",
        ".csv": "text/csv",
        ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".json": "application/json",
        ".xml": "application/xml",
    }
    return type_map.get(ext, "application/octet-stream")


def update_task_status(
    task_file: Path,
    status: str,
    result_summary: Optional[str] = None,
    skill_used: Optional[str] = None,
    error_message: Optional[str] = None,
) -> None:
    """
    Update the status of a task file.

    Args:
        task_file: Path to the task file.
        status: New status (pending, processing, done, error).
        result_summary: Optional summary of processing result.
        skill_used: Optional name of skill that processed the task.
        error_message: Optional error message if status is error.
    """
    task_data = parse_task_file(task_file)
    metadata = task_data["metadata"]
    body = task_data["body"]

    metadata["status"] = status
    if status in ("done", "error"):
        metadata["processed_at"] = datetime.now().isoformat(timespec="seconds")
    if result_summary:
        metadata["result_summary"] = result_summary
    if skill_used:
        metadata["skill_used"] = skill_used
    if error_message:
        metadata["error_message"] = error_message

    write_task_file(task_file, metadata, body)


def move_task_to_done(
    task_file: Path,
    vault_path: Optional[Path] = None,
) -> Path:
    """
    Move a task file from Needs_Action to Done.

    Args:
        task_file: Path to the task file to move.
        vault_path: Path to vault. Defaults to configured VAULT_PATH.

    Returns:
        Path to the moved task file.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    done_path = vault_path / "Done" / task_file.name
    task_file.rename(done_path)
    logger.info(f"Moved task to Done: {done_path}")
    return done_path


def get_vault_state(vault_path: Optional[Path] = None) -> dict[str, Any]:
    """
    Get current state of the vault.

    Returns counts of pending and done tasks, last activity, etc.

    Args:
        vault_path: Path to vault. Defaults to configured VAULT_PATH.

    Returns:
        Dictionary with vault state information.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    needs_action = vault_path / "Needs_Action"
    done = vault_path / "Done"

    pending_files = list(needs_action.glob("task-*.md"))
    done_files = list(done.glob("task-*.md"))

    # Find last activity
    last_activity = None
    all_tasks = pending_files + done_files
    if all_tasks:
        latest = max(all_tasks, key=lambda f: f.stat().st_mtime)
        last_activity = datetime.fromtimestamp(latest.stat().st_mtime)

    # Get recent done tasks
    recent_tasks = []
    done_files_sorted = sorted(done_files, key=lambda f: f.stat().st_mtime, reverse=True)
    for task_file in done_files_sorted[:5]:
        task_data = parse_task_file(task_file)
        recent_tasks.append({
            "file": task_file.name,
            "metadata": task_data["metadata"],
        })

    return {
        "pending_count": len(pending_files),
        "done_count": len(done_files),
        "last_activity": last_activity,
        "recent_tasks": recent_tasks,
    }


def update_dashboard(vault_path: Optional[Path] = None) -> None:
    """
    Update Dashboard.md with current vault state.

    Args:
        vault_path: Path to vault. Defaults to configured VAULT_PATH.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    state = get_vault_state(vault_path)
    dashboard_path = vault_path / "Dashboard.md"

    now = datetime.now()
    last_activity = state["last_activity"]
    last_activity_str = last_activity.strftime("%Y-%m-%d %H:%M:%S") if last_activity else "None"

    # Build recent activity table
    recent_rows = []
    for task in state["recent_tasks"]:
        meta = task["metadata"]
        time_str = ""
        if meta.get("processed_at"):
            try:
                dt = datetime.fromisoformat(meta["processed_at"])
                time_str = dt.strftime("%H:%M")
            except (ValueError, TypeError):
                time_str = "?"

        source = meta.get("source", "")
        filename = Path(source).name if source else "unknown"
        status = meta.get("status", "unknown").capitalize()
        skill = meta.get("skill_used", "-") or "-"

        recent_rows.append(f"| {time_str} | {filename} | {status} | {skill} |")

    recent_table = "\n".join(recent_rows) if recent_rows else "| - | No recent activity | - | - |"

    # Build pending tasks list
    needs_action = vault_path / "Needs_Action"
    pending_files = sorted(needs_action.glob("task-*.md"), key=lambda f: f.stat().st_mtime)
    pending_items = []
    for i, task_file in enumerate(pending_files[:10], 1):
        task_data = parse_task_file(task_file)
        source = task_data["metadata"].get("source", "")
        filename = Path(source).name if source else task_file.stem
        created = task_data["metadata"].get("created_at", "")
        time_str = ""
        if created:
            try:
                dt = datetime.fromisoformat(created)
                time_str = dt.strftime("%H:%M")
            except (ValueError, TypeError):
                pass
        pending_items.append(
            f"{i}. [[Needs_Action/{task_file.name}|{filename}]] - Pending since {time_str}"
        )

    pending_list = "\n".join(pending_items) if pending_items else "No pending tasks."

    # Get pending approvals count
    pending_approvals = get_pending_approvals(vault_path)
    pending_approval_count = len([a for a in pending_approvals if a.get("status") == "pending"])

    # Build approval queue table
    approval_rows = []
    for approval in pending_approvals[:5]:
        if approval.get("status") == "pending":
            aid = approval.get("id", "?")[:20]
            action = approval.get("action", "?")
            created = approval.get("created_at", "")[:10]
            expires = approval.get("expires_at", "")[:10]
            risk = approval.get("risk_level", "medium")
            approval_rows.append(f"| {aid} | {action} | {created} | {expires} | {risk} |")

    approval_table = "\n".join(approval_rows) if approval_rows else "| - | No pending approvals | - | - | - |"

    content = f"""# Dashboard

> Last updated: {now.strftime("%Y-%m-%d %H:%M:%S")}

## System Status

| Metric | Value |
|--------|-------|
| Pending Tasks | {state["pending_count"]} |
| Pending Approvals | {pending_approval_count} |
| Completed Tasks | {state["done_count"]} |
| Watcher Status | Unknown |
| Last Activity | {last_activity_str} |

## Approval Queue

| ID | Action | Created | Expires | Risk |
|----|--------|---------|---------|------|
{approval_table}

## Watcher Status

| Watcher | Status | Last Event | Events Today |
|---------|--------|------------|--------------|
| file | unknown | - | 0 |
| gmail | unknown | - | 0 |
| whatsapp | unknown | - | 0 |

## Recent Activity

| Time | Task | Status | Skill |
|------|------|--------|-------|
{recent_table}

## Pending Tasks

{pending_list}

## Quick Links

- [[Company_Handbook|AI Behavior Rules]]
- [[Skills/task-processor|Task Processor Skill]]
- [[Pending_Approval/|Approval Queue]]
- [[Logs/|System Logs]]
"""

    dashboard_path.write_text(content, encoding="utf-8")
    logger.info(f"Updated dashboard: {dashboard_path}")


def should_ignore_file(file_path: Path) -> bool:
    """
    Check if a file should be ignored by the watcher.

    Args:
        file_path: Path to check.

    Returns:
        True if file should be ignored.
    """
    # Check filename against ignore patterns
    if file_path.name in IGNORE_PATTERNS:
        return True

    # Check if any parent folder is in ignore patterns
    for part in file_path.parts:
        if part in IGNORE_PATTERNS:
            return True

    # Ignore hidden files (starting with .)
    if file_path.name.startswith("."):
        return True

    return False


# ============================================================================
# Silver Tier: Approval Workflow Functions
# ============================================================================


def generate_approval_id() -> str:
    """
    Generate a unique approval request ID.

    Format: approval-YYYYMMDD-HHMMSS-XXXX

    Returns:
        Unique approval ID string.
    """
    now = datetime.now()
    timestamp = now.strftime("%Y%m%d-%H%M%S")
    hash_input = f"{timestamp}-{now.microsecond}".encode()
    hash_suffix = hashlib.md5(hash_input).hexdigest()[:4]
    return f"approval-{timestamp}-{hash_suffix}"


def create_approval_request(
    action: str,
    payload: str,
    task_id: Optional[str] = None,
    risk_level: str = "medium",
    timeout_hours: int = 24,
    vault_path: Optional[Path] = None,
) -> Path:
    """
    Create an approval request file in Pending_Approval folder.

    Args:
        action: Action type (send_email, post_linkedin, execute_task).
        payload: Description and content of the action.
        task_id: Optional reference to originating task.
        risk_level: Risk level (low, medium, high).
        timeout_hours: Hours before approval expires.
        vault_path: Path to vault. Defaults to configured VAULT_PATH.

    Returns:
        Path to the created approval file.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    approval_id = generate_approval_id()
    approval_file = vault_path / "Pending_Approval" / f"{approval_id}.md"

    now = datetime.now()
    created_at = now.isoformat(timespec="seconds")
    expires_at = (now + timedelta(hours=timeout_hours)).isoformat(timespec="seconds")

    metadata = {
        "id": approval_id,
        "type": "approval_request",
        "action": action,
        "task_id": task_id,
        "created_at": created_at,
        "expires_at": expires_at,
        "status": "pending",
        "risk_level": risk_level,
        "approved_at": None,
        "approved_by": None,
        "rejected_at": None,
        "rejection_reason": None,
    }

    body = f"""# Approval Request: {action}

{payload}

## Instructions

- **To Approve**: Run `pai approve {approval_id}`
- **To Reject**: Run `pai reject {approval_id} --reason "your reason"`

## Metadata

- **Risk Level**: {risk_level}
- **Expires**: {expires_at}
"""

    write_task_file(approval_file, metadata, body)
    logger.info(f"Created approval request: {approval_id}")
    return approval_file


def get_pending_approvals(vault_path: Optional[Path] = None) -> list[dict[str, Any]]:
    """
    Get all pending approval requests.

    Args:
        vault_path: Path to vault. Defaults to configured VAULT_PATH.

    Returns:
        List of approval request metadata dictionaries.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    pending_folder = vault_path / "Pending_Approval"
    approvals = []

    for approval_file in pending_folder.glob("approval-*.md"):
        task_data = parse_task_file(approval_file)
        metadata = task_data["metadata"]

        # Check if expired
        if metadata.get("status") == "pending":
            expires_at = metadata.get("expires_at")
            if expires_at:
                try:
                    exp_dt = datetime.fromisoformat(expires_at)
                    if datetime.now() > exp_dt:
                        metadata["status"] = "expired"
                except (ValueError, TypeError):
                    pass

        approvals.append({
            "file": approval_file.name,
            "path": str(approval_file),
            **metadata,
        })

    # Sort by created_at descending
    approvals.sort(
        key=lambda x: x.get("created_at", ""),
        reverse=True,
    )
    return approvals


def update_approval_status(
    approval_id: str,
    status: str,
    reason: Optional[str] = None,
    approved_by: str = "user",
    vault_path: Optional[Path] = None,
) -> Optional[Path]:
    """
    Update the status of an approval request.

    Args:
        approval_id: The approval ID to update.
        status: New status (approved, rejected, expired).
        reason: Reason for rejection (required if rejecting).
        approved_by: Who approved/rejected (default: user).
        vault_path: Path to vault. Defaults to configured VAULT_PATH.

    Returns:
        Path to the moved file if status change requires move, None otherwise.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    pending_folder = vault_path / "Pending_Approval"
    approval_file = pending_folder / f"{approval_id}.md"

    if not approval_file.exists():
        logger.error(f"Approval not found: {approval_id}")
        return None

    task_data = parse_task_file(approval_file)
    metadata = task_data["metadata"]
    body = task_data["body"]

    now = datetime.now().isoformat(timespec="seconds")

    metadata["status"] = status
    if status == "approved":
        metadata["approved_at"] = now
        metadata["approved_by"] = approved_by
    elif status == "rejected":
        metadata["rejected_at"] = now
        metadata["rejection_reason"] = reason

    write_task_file(approval_file, metadata, body)
    logger.info(f"Updated approval {approval_id} to status: {status}")

    # Move based on status
    if status == "approved":
        dest = vault_path / "Needs_Action" / approval_file.name
        approval_file.rename(dest)
        logger.info(f"Moved approved request to Needs_Action: {dest}")
        return dest
    elif status in ("rejected", "expired"):
        dest = vault_path / "Done" / approval_file.name
        approval_file.rename(dest)
        logger.info(f"Moved {status} request to Done: {dest}")
        return dest

    return None


# ============================================================================
# Silver Tier: Audit Logging Functions
# ============================================================================


def log_audit_event(
    event_type: str,
    target_id: str,
    action: str,
    actor: str = "user",
    details: Optional[dict[str, Any]] = None,
    vault_path: Optional[Path] = None,
) -> bool:
    """
    Log an audit event to the audit log.

    Args:
        event_type: Event type (approval_granted, approval_rejected, action_executed).
        target_id: ID of the target (approval-xxx, task-xxx).
        action: Action being performed.
        actor: Who performed the action (user, system, scheduler).
        details: Additional details dictionary.
        vault_path: Path to vault. Defaults to configured VAULT_PATH.

    Returns:
        True if logged successfully, False otherwise.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    import json

    audit_dir = vault_path / "Logs" / "audit"
    audit_dir.mkdir(parents=True, exist_ok=True)

    today = datetime.now().strftime("%Y-%m-%d")
    audit_file = audit_dir / f"{today}.log"

    now = datetime.now()
    audit_id = f"audit-{now.strftime('%Y%m%d-%H%M%S')}-{hashlib.md5(str(now.microsecond).encode()).hexdigest()[:4]}"

    entry = {
        "id": audit_id,
        "timestamp": now.isoformat(timespec="seconds"),
        "event_type": event_type,
        "actor": actor,
        "target_id": target_id,
        "action": action,
        "details": details or {},
    }

    try:
        with open(audit_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
        logger.debug(f"Logged audit event: {audit_id}")
        return True
    except Exception as e:
        logger.error(f"Failed to log audit event: {e}")
        return False


def read_audit_log(
    date: Optional[str] = None,
    vault_path: Optional[Path] = None,
) -> list[dict[str, Any]]:
    """
    Read audit log entries for a specific date.

    Args:
        date: Date in YYYY-MM-DD format. Defaults to today.
        vault_path: Path to vault. Defaults to configured VAULT_PATH.

    Returns:
        List of audit log entries.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    import json

    if date is None:
        date = datetime.now().strftime("%Y-%m-%d")

    audit_file = vault_path / "Logs" / "audit" / f"{date}.log"

    if not audit_file.exists():
        return []

    entries = []
    try:
        with open(audit_file, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    entries.append(json.loads(line))
    except Exception as e:
        logger.error(f"Failed to read audit log: {e}")

    return entries
