"""
Approval workflow for Personal AI Assistant.

Provides functions for:
- Creating and routing approval requests
- Approving and rejecting tasks
- Checking expiration status
- Audit logging for all approval decisions

Per contracts/approval-format.md specification.
"""

from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from ..utils.config import get_vault_path
from ..utils.logging_config import get_logger
from ..utils.vault import (
    create_approval_request as vault_create_approval,
    get_pending_approvals,
    log_audit_event,
    parse_task_file,
    update_approval_status,
    write_task_file,
)

logger = get_logger("approval")

# Actions that require approval (from Company_Handbook.md)
APPROVAL_REQUIRED_ACTIONS = {
    "post_linkedin": {"risk_level": "high", "timeout_hours": 48},
    "send_email": {"risk_level": "medium", "timeout_hours": 24},
    "external_api": {"risk_level": "high", "timeout_hours": 24},
    "schedule_job": {"risk_level": "medium", "timeout_hours": 24},
    "modify_config": {"risk_level": "high", "timeout_hours": 24},
    "file_deletion": {"risk_level": "high", "timeout_hours": 12},
}

# Actions that auto-approve (no human needed)
AUTO_APPROVE_ACTIONS = {
    "dashboard_update",
    "log_operation",
    "task_status_change",
    "read_external_data",
    "internal_file_move",
}


def requires_approval(action: str) -> bool:
    """
    Check if an action requires human approval.

    Args:
        action: Action type string.

    Returns:
        True if approval required, False if auto-approve.
    """
    if action in AUTO_APPROVE_ACTIONS:
        return False
    return action in APPROVAL_REQUIRED_ACTIONS


def get_action_config(action: str) -> dict[str, Any]:
    """
    Get configuration for an action type.

    Args:
        action: Action type string.

    Returns:
        Dictionary with risk_level and timeout_hours.
    """
    return APPROVAL_REQUIRED_ACTIONS.get(
        action,
        {"risk_level": "medium", "timeout_hours": 24}
    )


def create_approval_request(
    action: str,
    payload: str,
    task_id: Optional[str] = None,
    risk_level: Optional[str] = None,
    timeout_hours: Optional[int] = None,
    vault_path: Optional[Path] = None,
) -> Optional[Path]:
    """
    Create an approval request file, routing based on action type.

    If the action is in AUTO_APPROVE_ACTIONS, returns None (no approval needed).
    Otherwise creates approval file in Pending_Approval folder.

    Args:
        action: Action type (send_email, post_linkedin, etc.).
        payload: Description and content of the action.
        task_id: Optional reference to originating task.
        risk_level: Override risk level (defaults to action config).
        timeout_hours: Override timeout (defaults to action config).
        vault_path: Path to vault.

    Returns:
        Path to approval file if created, None if auto-approved.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    # Check if auto-approve
    if not requires_approval(action):
        logger.info(f"Action '{action}' auto-approved (no human approval needed)")
        return None

    # Get action config
    config = get_action_config(action)
    actual_risk = risk_level or config["risk_level"]
    actual_timeout = timeout_hours or config["timeout_hours"]

    # Create approval request via vault function
    approval_path = vault_create_approval(
        action=action,
        payload=payload,
        task_id=task_id,
        risk_level=actual_risk,
        timeout_hours=actual_timeout,
        vault_path=vault_path,
    )

    # Log audit event
    log_audit_event(
        event_type="approval_created",
        target_id=approval_path.stem,
        action=action,
        actor="system",
        details={
            "task_id": task_id,
            "risk_level": actual_risk,
            "timeout_hours": actual_timeout,
        },
        vault_path=vault_path,
    )

    logger.info(f"Created approval request: {approval_path.name} for action '{action}'")
    return approval_path


def approve_task(
    approval_id: str,
    approved_by: str = "user",
    vault_path: Optional[Path] = None,
) -> Optional[Path]:
    """
    Approve a pending approval request.

    Updates status to 'approved', moves file to Needs_Action,
    and logs the decision to audit log.

    Args:
        approval_id: The approval ID to approve.
        approved_by: Who approved (default: user).
        vault_path: Path to vault.

    Returns:
        Path to the moved file in Needs_Action, None if failed.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    # Verify approval exists and is pending
    pending_file = vault_path / "Pending_Approval" / f"{approval_id}.md"
    if not pending_file.exists():
        logger.error(f"Approval not found: {approval_id}")
        return None

    task_data = parse_task_file(pending_file)
    metadata = task_data["metadata"]

    # Check if already processed
    if metadata.get("status") != "pending":
        logger.error(f"Approval {approval_id} is not pending (status: {metadata.get('status')})")
        return None

    # Check if expired
    if is_approval_expired(metadata):
        logger.error(f"Approval {approval_id} has expired")
        # Mark as expired
        update_approval_status(
            approval_id=approval_id,
            status="expired",
            vault_path=vault_path,
        )
        return None

    # Update status and move to Needs_Action
    result_path = update_approval_status(
        approval_id=approval_id,
        status="approved",
        approved_by=approved_by,
        vault_path=vault_path,
    )

    # Log audit event
    log_audit_event(
        event_type="approval_granted",
        target_id=approval_id,
        action=metadata.get("action", "unknown"),
        actor=approved_by,
        details={
            "task_id": metadata.get("task_id"),
            "risk_level": metadata.get("risk_level"),
        },
        vault_path=vault_path,
    )

    logger.info(f"Approved: {approval_id} by {approved_by}")
    return result_path


def reject_task(
    approval_id: str,
    reason: str,
    rejected_by: str = "user",
    vault_path: Optional[Path] = None,
) -> Optional[Path]:
    """
    Reject a pending approval request.

    Updates status to 'rejected', records reason, moves file to Done,
    and logs the decision to audit log.

    Args:
        approval_id: The approval ID to reject.
        reason: Reason for rejection (required).
        rejected_by: Who rejected (default: user).
        vault_path: Path to vault.

    Returns:
        Path to the moved file in Done, None if failed.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    if not reason or not reason.strip():
        logger.error("Rejection reason is required")
        return None

    # Verify approval exists and is pending
    pending_file = vault_path / "Pending_Approval" / f"{approval_id}.md"
    if not pending_file.exists():
        logger.error(f"Approval not found: {approval_id}")
        return None

    task_data = parse_task_file(pending_file)
    metadata = task_data["metadata"]

    # Check if already processed
    if metadata.get("status") != "pending":
        logger.error(f"Approval {approval_id} is not pending (status: {metadata.get('status')})")
        return None

    # Update status and move to Done
    result_path = update_approval_status(
        approval_id=approval_id,
        status="rejected",
        reason=reason,
        approved_by=rejected_by,
        vault_path=vault_path,
    )

    # Log audit event
    log_audit_event(
        event_type="approval_rejected",
        target_id=approval_id,
        action=metadata.get("action", "unknown"),
        actor=rejected_by,
        details={
            "task_id": metadata.get("task_id"),
            "risk_level": metadata.get("risk_level"),
            "rejection_reason": reason,
        },
        vault_path=vault_path,
    )

    logger.info(f"Rejected: {approval_id} by {rejected_by} - Reason: {reason}")
    return result_path


def is_approval_expired(metadata: dict[str, Any]) -> bool:
    """
    Check if an approval request has expired.

    Args:
        metadata: Approval metadata dictionary.

    Returns:
        True if expired, False otherwise.
    """
    expires_at = metadata.get("expires_at")
    if not expires_at:
        return False

    try:
        exp_dt = datetime.fromisoformat(expires_at)
        return datetime.now() > exp_dt
    except (ValueError, TypeError):
        return False


def check_and_mark_expired(vault_path: Optional[Path] = None) -> list[str]:
    """
    Check all pending approvals and mark expired ones.

    Does NOT auto-reject - just marks status as 'expired'.
    Expired approvals remain in Pending_Approval for user action.

    Args:
        vault_path: Path to vault.

    Returns:
        List of approval IDs that were marked expired.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    expired_ids = []
    pending_folder = vault_path / "Pending_Approval"

    for approval_file in pending_folder.glob("approval-*.md"):
        task_data = parse_task_file(approval_file)
        metadata = task_data["metadata"]

        if metadata.get("status") != "pending":
            continue

        if is_approval_expired(metadata):
            # Mark as expired (but don't move)
            metadata["status"] = "expired"
            write_task_file(approval_file, metadata, task_data["body"])

            # Log audit event
            log_audit_event(
                event_type="approval_expired",
                target_id=metadata.get("id", approval_file.stem),
                action=metadata.get("action", "unknown"),
                actor="system",
                details={
                    "task_id": metadata.get("task_id"),
                    "expires_at": metadata.get("expires_at"),
                },
                vault_path=vault_path,
            )

            expired_ids.append(metadata.get("id", approval_file.stem))
            logger.info(f"Marked as expired: {approval_file.stem}")

    return expired_ids


def get_approval_summary(vault_path: Optional[Path] = None) -> dict[str, Any]:
    """
    Get summary of approval queue status.

    Args:
        vault_path: Path to vault.

    Returns:
        Dictionary with counts and lists by status.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    approvals = get_pending_approvals(vault_path)

    summary = {
        "total": len(approvals),
        "pending": 0,
        "expired": 0,
        "by_action": {},
        "by_risk": {"low": 0, "medium": 0, "high": 0},
        "approvals": approvals,
    }

    for approval in approvals:
        status = approval.get("status", "pending")
        if status == "pending":
            summary["pending"] += 1
        elif status == "expired":
            summary["expired"] += 1

        action = approval.get("action", "unknown")
        summary["by_action"][action] = summary["by_action"].get(action, 0) + 1

        risk = approval.get("risk_level", "medium")
        if risk in summary["by_risk"]:
            summary["by_risk"][risk] += 1

    return summary


def get_approval_by_id(
    approval_id: str,
    vault_path: Optional[Path] = None,
) -> Optional[dict[str, Any]]:
    """
    Get a specific approval by ID.

    Args:
        approval_id: The approval ID to find.
        vault_path: Path to vault.

    Returns:
        Approval metadata dictionary, or None if not found.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    # Check in Pending_Approval first
    pending_file = vault_path / "Pending_Approval" / f"{approval_id}.md"
    if pending_file.exists():
        task_data = parse_task_file(pending_file)
        return {
            "file": pending_file.name,
            "path": str(pending_file),
            "body": task_data["body"],
            **task_data["metadata"],
        }

    # Check in Done
    done_file = vault_path / "Done" / f"{approval_id}.md"
    if done_file.exists():
        task_data = parse_task_file(done_file)
        return {
            "file": done_file.name,
            "path": str(done_file),
            "body": task_data["body"],
            **task_data["metadata"],
        }

    # Check in Needs_Action (approved but not yet executed)
    needs_action_file = vault_path / "Needs_Action" / f"{approval_id}.md"
    if needs_action_file.exists():
        task_data = parse_task_file(needs_action_file)
        return {
            "file": needs_action_file.name,
            "path": str(needs_action_file),
            "body": task_data["body"],
            **task_data["metadata"],
        }

    return None
