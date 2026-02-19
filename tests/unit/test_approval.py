"""
Unit tests for approval workflow module.
"""

import pytest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from src.workflows.approval import (
    create_approval_request,
    approve_task,
    reject_task,
    get_pending_approvals,
    get_approval_by_id,
    get_approval_summary,
    check_and_mark_expired,
)
from src.utils.vault import (
    ensure_silver_tier_structure,
    parse_task_file,
)


@pytest.fixture
def temp_vault(tmp_path):
    """Create a temporary vault with Silver Tier structure."""
    vault_path = tmp_path / "test-vault"
    ensure_silver_tier_structure(vault_path)
    return vault_path


class TestCreateApprovalRequest:
    """Tests for create_approval_request function."""

    def test_creates_approval_file(self, temp_vault):
        """Test that approval request creates a file."""
        result = create_approval_request(
            task_id="test-123",
            action="send_email",
            payload="To: test@example.com\nBody: Hello",
            risk_level="medium",
            vault_path=temp_vault,
        )

        assert result is not None
        assert result.exists()
        assert result.parent.name == "Pending_Approval"

    def test_approval_metadata(self, temp_vault):
        """Test that approval metadata is correctly set."""
        result = create_approval_request(
            task_id="test-456",
            action="post_linkedin",
            payload="Post content here",
            risk_level="high",
            vault_path=temp_vault,
        )

        task_data = parse_task_file(result)
        meta = task_data["metadata"]

        assert meta["type"] == "approval_request"
        assert meta["action"] == "post_linkedin"
        assert meta["risk_level"] == "high"
        assert meta["status"] == "pending"
        assert meta["task_id"] == "test-456"
        assert "created_at" in meta
        assert "expires_at" in meta

    def test_approval_expiration(self, temp_vault):
        """Test that approval expiration is set correctly."""
        result = create_approval_request(
            task_id="test-789",
            action="send_email",
            payload="Test payload",
            timeout_hours=48,
            vault_path=temp_vault,
        )

        task_data = parse_task_file(result)
        created = datetime.fromisoformat(task_data["metadata"]["created_at"])
        expires = datetime.fromisoformat(task_data["metadata"]["expires_at"])

        # Should expire in ~48 hours
        delta = expires - created
        assert 47 < delta.total_seconds() / 3600 < 49


class TestApproveTask:
    """Tests for approve_task function."""

    def test_approve_moves_to_needs_action(self, temp_vault):
        """Test that approving moves file to Needs_Action."""
        # Create approval
        approval_path = create_approval_request(
            task_id="test-approve-1",
            action="send_email",
            payload="Test email content",
            vault_path=temp_vault,
        )

        approval_id = approval_path.stem

        # Approve
        result = approve_task(approval_id, approved_by="user", vault_path=temp_vault)

        assert result is not None
        assert result.parent.name == "Needs_Action"
        assert not approval_path.exists()  # Original moved

    def test_approve_updates_metadata(self, temp_vault):
        """Test that approval updates metadata correctly."""
        approval_path = create_approval_request(
            task_id="test-approve-2",
            action="send_email",
            payload="Test email content",
            vault_path=temp_vault,
        )

        approval_id = approval_path.stem
        result = approve_task(approval_id, approved_by="admin", vault_path=temp_vault)

        task_data = parse_task_file(result)
        meta = task_data["metadata"]

        assert meta["status"] == "approved"
        assert meta["approved_by"] == "admin"
        assert "approved_at" in meta


class TestRejectTask:
    """Tests for reject_task function."""

    def test_reject_moves_to_done(self, temp_vault):
        """Test that rejecting moves file to Done."""
        approval_path = create_approval_request(
            task_id="test-reject-1",
            action="send_email",
            payload="Test email content",
            vault_path=temp_vault,
        )

        approval_id = approval_path.stem

        result = reject_task(
            approval_id,
            reason="Not appropriate",
            rejected_by="user",
            vault_path=temp_vault,
        )

        assert result is not None
        assert result.parent.name == "Done"
        assert not approval_path.exists()

    def test_reject_updates_metadata(self, temp_vault):
        """Test that rejection updates metadata correctly."""
        approval_path = create_approval_request(
            task_id="test-reject-2",
            action="send_email",
            payload="Test email content",
            vault_path=temp_vault,
        )

        approval_id = approval_path.stem
        result = reject_task(
            approval_id,
            reason="Wrong content",
            rejected_by="admin",
            vault_path=temp_vault,
        )

        task_data = parse_task_file(result)
        meta = task_data["metadata"]

        assert meta["status"] == "rejected"
        # Note: rejected_by is stored in audit log, rejection_reason in task
        assert meta["rejection_reason"] == "Wrong content"
        assert "rejected_at" in meta


class TestGetPendingApprovals:
    """Tests for get_pending_approvals function."""

    def test_returns_empty_for_empty_vault(self, temp_vault):
        """Test returns empty list when no approvals."""
        result = get_pending_approvals(temp_vault)
        assert result == []

    def test_returns_pending_approvals(self, temp_vault):
        """Test returns list of pending approvals."""
        # Create multiple approvals (use actions that require approval)
        create_approval_request(
            task_id="pending-1",
            action="send_email",
            payload="Email content 1",
            vault_path=temp_vault,
        )
        create_approval_request(
            task_id="pending-2",
            action="post_linkedin",
            payload="LinkedIn content 2",
            vault_path=temp_vault,
        )

        result = get_pending_approvals(temp_vault)

        assert len(result) == 2
        assert all(a["status"] == "pending" for a in result)


class TestGetApprovalById:
    """Tests for get_approval_by_id function."""

    def test_finds_existing_approval(self, temp_vault):
        """Test finding an existing approval."""
        approval_path = create_approval_request(
            task_id="find-me",
            action="send_email",
            payload="Key: value",
            vault_path=temp_vault,
        )

        approval_id = approval_path.stem

        result = get_approval_by_id(approval_id, temp_vault)

        assert result is not None
        assert result["id"] == approval_id
        assert result["task_id"] == "find-me"

    def test_returns_none_for_missing(self, temp_vault):
        """Test returns None for non-existent approval."""
        result = get_approval_by_id("nonexistent-id", temp_vault)
        assert result is None


class TestGetApprovalSummary:
    """Tests for get_approval_summary function."""

    def test_summary_counts(self, temp_vault):
        """Test summary returns correct counts."""
        # Create 2 pending (use actions that require approval)
        create_approval_request(
            task_id="s1",
            action="send_email",
            payload="Email 1",
            vault_path=temp_vault,
        )
        create_approval_request(
            task_id="s2",
            action="post_linkedin",
            payload="Post 2",
            vault_path=temp_vault,
        )

        summary = get_approval_summary(temp_vault)

        assert summary["pending"] == 2
        assert summary["total"] == 2
        assert len(summary["approvals"]) == 2


class TestCheckAndMarkExpired:
    """Tests for check_and_mark_expired function."""

    def test_marks_expired_approvals(self, temp_vault):
        """Test that expired approvals are marked."""
        # Create an approval with past expiration (use negative timeout)
        approval_path = create_approval_request(
            task_id="expired-test",
            action="send_email",
            payload="Test content",
            timeout_hours=-1,  # Already expired
            vault_path=temp_vault,
        )

        expired = check_and_mark_expired(temp_vault)

        # Should find the expired approval
        assert len(expired) == 1

        # Check it was marked as expired
        task_data = parse_task_file(approval_path)
        assert task_data["metadata"]["status"] == "expired"

    def test_does_not_expire_valid_approvals(self, temp_vault):
        """Test that valid approvals are not expired."""
        create_approval_request(
            task_id="valid-test",
            action="send_email",
            payload="Test content",
            timeout_hours=24,  # Future expiration
            vault_path=temp_vault,
        )

        expired = check_and_mark_expired(temp_vault)
        assert len(expired) == 0
