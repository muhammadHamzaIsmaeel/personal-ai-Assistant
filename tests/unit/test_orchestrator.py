"""
Unit tests for workflow orchestrator module.
"""

import pytest
from pathlib import Path

from src.workflows.orchestrator import (
    register_action_handler,
    execute_approved_action,
    process_approved_actions,
    get_orchestrator_status,
    ACTION_HANDLERS,
)
from src.workflows.approval import (
    create_approval_request,
    approve_task,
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


@pytest.fixture
def mock_handler():
    """Create a mock handler that tracks calls."""
    calls = []

    def handler(task_data, vault_path):
        calls.append({"task_data": task_data, "vault_path": vault_path})
        return True

    handler.calls = calls
    return handler


class TestRegisterActionHandler:
    """Tests for register_action_handler function."""

    def test_registers_handler(self):
        """Test that handler is registered."""

        def my_handler(task_data, vault_path):
            return True

        register_action_handler("test_action", my_handler)

        assert "test_action" in ACTION_HANDLERS
        assert ACTION_HANDLERS["test_action"] == my_handler

        # Cleanup
        del ACTION_HANDLERS["test_action"]


class TestExecuteApprovedAction:
    """Tests for execute_approved_action function."""

    def test_executes_approved_action(self, temp_vault, mock_handler):
        """Test executing an approved action."""
        # Register handler (overwrite existing placeholder)
        original_handler = ACTION_HANDLERS.get("send_email")
        register_action_handler("send_email", mock_handler)

        try:
            # Create and approve request (use action that requires approval)
            approval_path = create_approval_request(
                task_id="exec-test-1",
                action="send_email",
                payload="Data: test content",
                vault_path=temp_vault,
            )
            approval_id = approval_path.stem

            result_path = approve_task(approval_id, approved_by="user", vault_path=temp_vault)

            # Execute
            success = execute_approved_action(result_path, temp_vault)

            assert success is True
            assert len(mock_handler.calls) == 1

            # Check file moved to Done
            done_files = list((temp_vault / "Done").glob(f"{approval_id}*"))
            assert len(done_files) == 1

        finally:
            # Restore original handler
            if original_handler:
                ACTION_HANDLERS["send_email"] = original_handler

    def test_skips_non_approved(self, temp_vault):
        """Test that non-approved files are skipped."""
        # Create pending approval (not approved) - use action that requires approval
        approval_path = create_approval_request(
            task_id="skip-test",
            action="send_email",
            payload="Test content",
            vault_path=temp_vault,
        )

        success = execute_approved_action(approval_path, temp_vault)

        # Should not execute pending approval
        assert success is False

    def test_handles_missing_handler(self, temp_vault):
        """Test handling of missing action handler."""
        # Create and approve with action that requires approval
        approval_path = create_approval_request(
            task_id="missing-handler-test",
            action="file_deletion",  # Requires approval but remove handler
            payload="Test content",
            vault_path=temp_vault,
        )
        approval_id = approval_path.stem

        result_path = approve_task(approval_id, approved_by="user", vault_path=temp_vault)

        # Remove any existing handler
        original_handler = ACTION_HANDLERS.pop("file_deletion", None)

        try:
            success = execute_approved_action(result_path, temp_vault)

            # Should fail but not crash
            assert success is False

            # File should be moved to Done with error status
            done_files = list((temp_vault / "Done").glob(f"{approval_id}*"))
            assert len(done_files) == 1

            task_data = parse_task_file(done_files[0])
            assert task_data["metadata"]["status"] == "error"

        finally:
            # Restore original handler if existed
            if original_handler:
                ACTION_HANDLERS["file_deletion"] = original_handler


class TestProcessApprovedActions:
    """Tests for process_approved_actions function."""

    def test_processes_all_approved(self, temp_vault, mock_handler):
        """Test processing multiple approved actions."""
        # Use an action that requires approval and register our handler
        original_handler = ACTION_HANDLERS.get("external_api")
        register_action_handler("external_api", mock_handler)

        try:
            # Create and approve multiple
            for i in range(3):
                approval_path = create_approval_request(
                    task_id=f"batch-{i}",
                    action="external_api",
                    payload=f"Index: {i}",
                    vault_path=temp_vault,
                )
                approve_task(approval_path.stem, approved_by="user", vault_path=temp_vault)

            # Process all
            results = process_approved_actions(temp_vault)

            assert results["processed"] == 3
            assert results["success"] == 3
            assert results["failed"] == 0
            assert len(mock_handler.calls) == 3

        finally:
            # Restore original handler
            if original_handler:
                ACTION_HANDLERS["external_api"] = original_handler

    def test_returns_empty_for_no_approvals(self, temp_vault):
        """Test returns zeros when no approved actions."""
        results = process_approved_actions(temp_vault)

        assert results["processed"] == 0
        assert results["success"] == 0
        assert results["failed"] == 0


class TestGetOrchestratorStatus:
    """Tests for get_orchestrator_status function."""

    def test_returns_status_dict(self, temp_vault):
        """Test status returns expected structure."""
        status = get_orchestrator_status(temp_vault)

        assert "pending_approvals" in status
        assert "expired_approvals" in status
        assert "approved_waiting" in status
        assert "registered_handlers" in status
        assert "timestamp" in status

    def test_counts_pending_approvals(self, temp_vault):
        """Test correct count of pending approvals."""
        # Create pending approvals (use action that requires approval)
        for i in range(2):
            create_approval_request(
                task_id=f"status-test-{i}",
                action="send_email",
                payload="Test content",
                vault_path=temp_vault,
            )

        status = get_orchestrator_status(temp_vault)

        assert status["pending_approvals"] == 2
