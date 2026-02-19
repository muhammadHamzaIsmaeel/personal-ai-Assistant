"""
Workflow orchestrator for Personal AI Assistant.

Watches the Pending_Approval folder and executes approved actions.
Provides the main loop for processing approved requests.
"""

import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Optional

from ..utils.config import get_vault_path
from ..utils.logging_config import get_logger
from ..utils.vault import (
    log_audit_event,
    move_task_to_done,
    parse_task_file,
    update_task_status,
)
from .approval import check_and_mark_expired, get_pending_approvals

logger = get_logger("orchestrator")

# Action handlers registry
# Maps action types to handler functions
ACTION_HANDLERS: dict[str, Callable[[dict[str, Any], Path], bool]] = {}


def register_action_handler(action: str, handler: Callable[[dict[str, Any], Path], bool]) -> None:
    """
    Register a handler function for an action type.

    Args:
        action: Action type string (e.g., 'post_linkedin', 'send_email').
        handler: Function that takes (approval_data, vault_path) and returns success bool.
    """
    ACTION_HANDLERS[action] = handler
    logger.info(f"Registered handler for action: {action}")


def execute_approved_action(
    approval_file: Path,
    vault_path: Optional[Path] = None,
) -> bool:
    """
    Execute an approved action.

    Reads the approval file, finds the appropriate handler,
    executes it, and updates the file status.

    Args:
        approval_file: Path to the approved action file in Needs_Action.
        vault_path: Path to vault.

    Returns:
        True if action executed successfully, False otherwise.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    task_data = parse_task_file(approval_file)
    metadata = task_data["metadata"]

    # Verify this is an approved action
    if metadata.get("type") != "approval_request":
        logger.debug(f"Skipping non-approval file: {approval_file.name}")
        return False

    if metadata.get("status") != "approved":
        logger.warning(f"Action not approved: {approval_file.name} (status: {metadata.get('status')})")
        return False

    action = metadata.get("action")
    approval_id = metadata.get("id", approval_file.stem)

    logger.info(f"Executing approved action: {action} ({approval_id})")

    # Find handler
    handler = ACTION_HANDLERS.get(action)
    if not handler:
        logger.warning(f"No handler registered for action: {action}")
        # Mark as error and move to Done
        update_task_status(
            approval_file,
            status="error",
            error_message=f"No handler registered for action type: {action}",
        )
        move_task_to_done(approval_file, vault_path)

        log_audit_event(
            event_type="action_failed",
            target_id=approval_id,
            action=action,
            actor="system",
            details={"error": "No handler registered"},
            vault_path=vault_path,
        )
        return False

    # Execute handler
    try:
        success = handler(task_data, vault_path)

        if success:
            update_task_status(
                approval_file,
                status="done",
                result_summary=f"Action '{action}' executed successfully",
            )
            log_audit_event(
                event_type="action_executed",
                target_id=approval_id,
                action=action,
                actor="system",
                details={"result": "success"},
                vault_path=vault_path,
            )
            logger.info(f"Action executed successfully: {approval_id}")
        else:
            update_task_status(
                approval_file,
                status="error",
                error_message=f"Action '{action}' handler returned failure",
            )
            log_audit_event(
                event_type="action_failed",
                target_id=approval_id,
                action=action,
                actor="system",
                details={"result": "handler returned false"},
                vault_path=vault_path,
            )
            logger.error(f"Action handler returned failure: {approval_id}")

        # Move to Done regardless
        move_task_to_done(approval_file, vault_path)
        return success

    except Exception as e:
        logger.exception(f"Error executing action {approval_id}: {e}")
        update_task_status(
            approval_file,
            status="error",
            error_message=str(e),
        )
        move_task_to_done(approval_file, vault_path)

        log_audit_event(
            event_type="action_failed",
            target_id=approval_id,
            action=action,
            actor="system",
            details={"error": str(e)},
            vault_path=vault_path,
        )
        return False


def process_approved_actions(vault_path: Optional[Path] = None) -> dict[str, int]:
    """
    Process all approved actions in Needs_Action folder.

    Finds approval files that have been approved and executes them.

    Args:
        vault_path: Path to vault.

    Returns:
        Dictionary with counts: processed, success, failed.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    needs_action = vault_path / "Needs_Action"
    results = {"processed": 0, "success": 0, "failed": 0}

    # Find approved action files
    for approval_file in needs_action.glob("approval-*.md"):
        task_data = parse_task_file(approval_file)
        metadata = task_data["metadata"]

        if metadata.get("type") != "approval_request":
            continue

        if metadata.get("status") != "approved":
            continue

        results["processed"] += 1

        if execute_approved_action(approval_file, vault_path):
            results["success"] += 1
        else:
            results["failed"] += 1

    return results


def run_orchestrator_loop(
    vault_path: Optional[Path] = None,
    poll_interval: int = 30,
    expiration_check_interval: int = 300,
) -> None:
    """
    Run the orchestrator main loop.

    Continuously monitors for approved actions and executes them.
    Also periodically checks for expired approvals.

    Args:
        vault_path: Path to vault.
        poll_interval: Seconds between processing checks.
        expiration_check_interval: Seconds between expiration checks.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    logger.info("Starting orchestrator loop")
    logger.info(f"Poll interval: {poll_interval}s, Expiration check: {expiration_check_interval}s")

    last_expiration_check = 0

    try:
        while True:
            now = time.time()

            # Check for expired approvals periodically
            if now - last_expiration_check >= expiration_check_interval:
                expired = check_and_mark_expired(vault_path)
                if expired:
                    logger.info(f"Marked {len(expired)} approvals as expired")
                last_expiration_check = now

            # Process approved actions
            results = process_approved_actions(vault_path)
            if results["processed"] > 0:
                logger.info(
                    f"Processed {results['processed']} actions: "
                    f"{results['success']} success, {results['failed']} failed"
                )

            time.sleep(poll_interval)

    except KeyboardInterrupt:
        logger.info("Orchestrator stopped by user")
    except Exception as e:
        logger.exception(f"Orchestrator error: {e}")
        raise


def get_orchestrator_status(vault_path: Optional[Path] = None) -> dict[str, Any]:
    """
    Get current orchestrator status.

    Args:
        vault_path: Path to vault.

    Returns:
        Dictionary with status information.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    pending = get_pending_approvals(vault_path)
    needs_action = vault_path / "Needs_Action"

    # Count approved actions waiting to be executed
    approved_waiting = 0
    for approval_file in needs_action.glob("approval-*.md"):
        task_data = parse_task_file(approval_file)
        if task_data["metadata"].get("status") == "approved":
            approved_waiting += 1

    return {
        "pending_approvals": len([p for p in pending if p.get("status") == "pending"]),
        "expired_approvals": len([p for p in pending if p.get("status") == "expired"]),
        "approved_waiting": approved_waiting,
        "registered_handlers": list(ACTION_HANDLERS.keys()),
        "timestamp": datetime.now().isoformat(timespec="seconds"),
    }


# Default handlers for common actions (placeholders)
def _placeholder_handler(task_data: dict[str, Any], vault_path: Path) -> bool:
    """Placeholder handler that logs and succeeds."""
    metadata = task_data.get("metadata", {})
    action = metadata.get("action", "unknown")
    logger.warning(f"Using placeholder handler for action: {action}")
    logger.info(f"Action payload would be executed here: {task_data.get('body', '')[:100]}...")
    return True


def _linkedin_post_handler(task_data: dict[str, Any], vault_path: Path) -> bool:
    """Handler for LinkedIn post actions."""
    from ..integrations.linkedin_client import (
        LinkedInAuthError,
        LinkedInClient,
        LinkedInRateLimitError,
    )

    metadata = task_data.get("metadata", {})
    body = task_data.get("body", "")

    # Extract post content from task body
    content = body

    # Try to find post content section (from linkedin-poster.md skill)
    if "## Post Content" in body:
        start = body.find("## Post Content")
        end = body.find("##", start + 1)
        if end == -1:
            end = len(body)
        content = body[start + len("## Post Content") :].strip()
        # Remove any trailing sections
        if "---" in content:
            content = content[: content.find("---")].strip()

    if not content:
        logger.error("No content found in task for LinkedIn post")
        return False

    try:
        client = LinkedInClient(vault_path=vault_path)

        # Try cookie auth first
        if not client.authenticate_with_cookies():
            logger.error("LinkedIn authentication required. Run: pai linkedin auth")
            return False

        result = client.post_text(content)
        return result.get("success", False)

    except LinkedInRateLimitError as e:
        logger.warning(f"LinkedIn rate limit: wait {e.wait_seconds}s")
        return False

    except LinkedInAuthError as e:
        logger.error(f"LinkedIn authentication error: {e}")
        return False

    except Exception as e:
        logger.error(f"LinkedIn post handler error: {e}")
        return False


# Register handlers for known action types
register_action_handler("send_email", _placeholder_handler)
register_action_handler("post_linkedin", _linkedin_post_handler)
register_action_handler("execute_task", _placeholder_handler)
register_action_handler("external_api", _placeholder_handler)
register_action_handler("schedule_job", _placeholder_handler)
register_action_handler("modify_config", _placeholder_handler)
