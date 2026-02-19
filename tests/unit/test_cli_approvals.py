"""
Unit tests for CLI approval commands.
"""

import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
import argparse

from src.cli.main import (
    cmd_approve,
    cmd_reject,
    cmd_approvals_list,
    cmd_approvals_show,
    cmd_init_silver,
)
from src.workflows.approval import create_approval_request
from src.utils.vault import ensure_silver_tier_structure


@pytest.fixture
def temp_vault(tmp_path):
    """Create a temporary vault with Silver Tier structure."""
    vault_path = tmp_path / "test-vault"
    ensure_silver_tier_structure(vault_path)
    return vault_path


@pytest.fixture
def mock_args(temp_vault):
    """Create mock args namespace."""
    args = argparse.Namespace()
    args.vault_path = str(temp_vault)
    return args


class TestCmdApprove:
    """Tests for cmd_approve function."""

    def test_approve_success(self, temp_vault, mock_args, capsys):
        """Test successful approval."""
        # Create approval
        approval_path = create_approval_request(
            task_id="cli-approve-1",
            action="send_email",
            payload="Test content",
            vault_path=temp_vault,
        )
        mock_args.approval_id = approval_path.stem

        result = cmd_approve(mock_args)

        assert result == 0
        captured = capsys.readouterr()
        assert "Approved" in captured.out

    def test_approve_not_found(self, temp_vault, mock_args, capsys):
        """Test approving non-existent approval."""
        mock_args.approval_id = "nonexistent-id"

        result = cmd_approve(mock_args)

        assert result == 1
        captured = capsys.readouterr()
        assert "not found" in captured.err

    def test_approve_already_approved(self, temp_vault, mock_args, capsys):
        """Test approving already approved request."""
        from src.workflows.approval import approve_task

        # Create and approve
        approval_path = create_approval_request(
            task_id="cli-approve-2",
            action="send_email",
            payload="Test content",
            vault_path=temp_vault,
        )
        approval_id = approval_path.stem
        approve_task(approval_id, approved_by="user", vault_path=temp_vault)

        mock_args.approval_id = approval_id

        result = cmd_approve(mock_args)

        assert result == 1
        captured = capsys.readouterr()
        assert "not pending" in captured.err or "not found" in captured.err


class TestCmdReject:
    """Tests for cmd_reject function."""

    def test_reject_success(self, temp_vault, mock_args, capsys):
        """Test successful rejection."""
        # Create approval
        approval_path = create_approval_request(
            task_id="cli-reject-1",
            action="send_email",
            payload="Test content",
            vault_path=temp_vault,
        )
        mock_args.approval_id = approval_path.stem
        mock_args.reason = "Test rejection reason"

        result = cmd_reject(mock_args)

        assert result == 0
        captured = capsys.readouterr()
        assert "Rejected" in captured.out

    def test_reject_requires_reason(self, temp_vault, mock_args, capsys):
        """Test rejection requires a reason."""
        approval_path = create_approval_request(
            task_id="cli-reject-2",
            action="send_email",
            payload="Test content",
            vault_path=temp_vault,
        )
        mock_args.approval_id = approval_path.stem
        mock_args.reason = None

        result = cmd_reject(mock_args)

        assert result == 1
        captured = capsys.readouterr()
        assert "reason is required" in captured.err

    def test_reject_not_found(self, temp_vault, mock_args, capsys):
        """Test rejecting non-existent approval."""
        mock_args.approval_id = "nonexistent-id"
        mock_args.reason = "Some reason"

        result = cmd_reject(mock_args)

        assert result == 1
        captured = capsys.readouterr()
        assert "not found" in captured.err


class TestCmdApprovalsList:
    """Tests for cmd_approvals_list function."""

    def test_list_empty(self, temp_vault, mock_args, capsys):
        """Test listing empty approvals."""
        result = cmd_approvals_list(mock_args)

        assert result == 0
        captured = capsys.readouterr()
        assert "No pending approvals" in captured.out

    def test_list_with_approvals(self, temp_vault, mock_args, capsys):
        """Test listing pending approvals."""
        # Create approvals
        create_approval_request(
            task_id="list-1",
            action="send_email",
            payload="Test content",
            vault_path=temp_vault,
        )
        create_approval_request(
            task_id="list-2",
            action="post_linkedin",
            payload="Test content",
            vault_path=temp_vault,
        )

        result = cmd_approvals_list(mock_args)

        assert result == 0
        captured = capsys.readouterr()
        assert "send_email" in captured.out
        assert "post_linkedin" in captured.out


class TestCmdApprovalsShow:
    """Tests for cmd_approvals_show function."""

    def test_show_approval(self, temp_vault, mock_args, capsys):
        """Test showing approval details."""
        approval_path = create_approval_request(
            task_id="show-1",
            action="send_email",
            payload="To: test@example.com",
            risk_level="high",
            vault_path=temp_vault,
        )
        mock_args.approval_id = approval_path.stem

        result = cmd_approvals_show(mock_args)

        assert result == 0
        captured = capsys.readouterr()
        assert "send_email" in captured.out
        assert "high" in captured.out

    def test_show_not_found(self, temp_vault, mock_args, capsys):
        """Test showing non-existent approval."""
        mock_args.approval_id = "nonexistent-id"

        result = cmd_approvals_show(mock_args)

        assert result == 1
        captured = capsys.readouterr()
        assert "not found" in captured.err


class TestCmdInitSilver:
    """Tests for cmd_init_silver function."""

    def test_init_silver_creates_folders(self, tmp_path, capsys):
        """Test Silver Tier initialization creates folders."""
        vault_path = tmp_path / "new-vault"

        args = argparse.Namespace()
        args.vault_path = str(vault_path)

        result = cmd_init_silver(args)

        assert result == 0
        assert (vault_path / "Pending_Approval").exists()
        assert (vault_path / "Plans").exists()
        assert (vault_path / "Inbox" / "media").exists()
        assert (vault_path / "Logs" / "audit").exists()

        captured = capsys.readouterr()
        assert "Silver Tier initialized" in captured.out
