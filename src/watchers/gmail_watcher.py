"""
Gmail Watcher for Personal AI Assistant.

Monitors Gmail inbox for new emails matching configured filters
and creates tasks in the vault.
"""

import signal
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import yaml

from ..integrations.gmail_client import GmailClient
from ..utils.config import (
    get_gmail_filters,
    get_gmail_poll_interval,
    get_vault_path,
)
from ..utils.logging_config import get_logger
from ..utils.vault import create_task_file, ensure_silver_tier_structure

logger = get_logger("gmail_watcher")


class GmailWatcher:
    """
    Gmail email watcher that creates tasks from emails.

    Monitors Gmail for new emails matching configured filters,
    converts them to tasks, and saves them in the vault.
    """

    def __init__(
        self,
        vault_path: Optional[Path] = None,
        poll_interval: Optional[int] = None,
        filters: Optional[list[dict]] = None,
    ):
        """
        Initialize Gmail watcher.

        Args:
            vault_path: Path to Obsidian vault.
            poll_interval: Seconds between Gmail checks.
            filters: Email filter configurations.
        """
        self.vault_path = vault_path or get_vault_path()
        self.poll_interval = poll_interval or get_gmail_poll_interval()
        self.filters = filters or get_gmail_filters()

        self.client = GmailClient()
        self.running = False
        self.checkpoint_path = self.vault_path / "Logs" / "watcher-state" / "gmail.yaml"

        # Ensure vault structure
        ensure_silver_tier_structure(self.vault_path)

        # AI-Processed label ID (created on first use)
        self._processed_label_id: Optional[str] = None

        logger.info(f"GmailWatcher initialized: poll_interval={self.poll_interval}s")

    def start(self) -> None:
        """Start the Gmail watcher polling loop."""
        logger.info("Starting Gmail watcher")

        # Authenticate
        if not self.client.authenticate():
            logger.error("Gmail authentication failed")
            raise RuntimeError("Gmail authentication failed")

        # Get or create AI-Processed label
        self._ensure_ai_label()

        # Load checkpoint
        checkpoint = self._load_checkpoint()
        history_id = checkpoint.get("history_id") if checkpoint else None

        # If no checkpoint, get current history ID (don't process old emails)
        if not history_id:
            history_id = self.client.get_history_id()
            self._save_checkpoint(history_id=history_id, processed_count=0)
            logger.info(f"Starting fresh with history ID: {history_id}")

        self.running = True

        # Set up signal handlers
        signal.signal(signal.SIGINT, self._handle_shutdown)
        signal.signal(signal.SIGTERM, self._handle_shutdown)

        try:
            self._run_poll_loop(history_id)
        except Exception as e:
            logger.exception(f"Gmail watcher error: {e}")
            raise
        finally:
            self.running = False
            logger.info("Gmail watcher stopped")

    def stop(self) -> None:
        """Stop the Gmail watcher."""
        logger.info("Stopping Gmail watcher")
        self.running = False

    def _handle_shutdown(self, signum, frame) -> None:
        """Handle shutdown signals gracefully."""
        logger.info(f"Received signal {signum}, shutting down")
        self.stop()

    def _run_poll_loop(self, initial_history_id: Optional[str]) -> None:
        """
        Run the main polling loop.

        Args:
            initial_history_id: Starting history ID for incremental sync.
        """
        history_id = initial_history_id
        processed_count = 0

        while self.running:
            try:
                # Get new messages since last check
                new_message_ids, new_history_id = self.client.get_history_changes(
                    start_history_id=history_id,
                )

                if new_message_ids:
                    logger.info(f"Found {len(new_message_ids)} new messages")

                    for message_id in new_message_ids:
                        if not self.running:
                            break

                        # Fetch email details
                        email = self.client._fetch_email_details(message_id)
                        if not email:
                            continue

                        # Check if already processed
                        if self._is_processed(email):
                            logger.debug(f"Skipping already processed email: {message_id}")
                            continue

                        # Check against filters
                        matching_filter = self._matches_filters(email)
                        if matching_filter:
                            logger.info(
                                f"Email matches filter '{matching_filter['name']}': "
                                f"{email['subject'][:50]}"
                            )

                            # Create task
                            task_path = self._create_email_task(email, matching_filter)
                            if task_path:
                                processed_count += 1
                                logger.info(f"Created task: {task_path.name}")

                                # Mark as processed
                                self._mark_processed(email["id"])

                # Update history ID
                if new_history_id:
                    history_id = new_history_id
                    self._save_checkpoint(history_id=history_id, processed_count=processed_count)

            except Exception as e:
                logger.error(f"Poll loop error: {e}")
                # On history ID expired, get fresh one
                if "404" in str(e) or "history" in str(e).lower():
                    history_id = self.client.get_history_id()
                    logger.warning(f"Reset to fresh history ID: {history_id}")

            # Wait for next poll
            if self.running:
                time.sleep(self.poll_interval)

    def _matches_filters(self, email: dict[str, Any]) -> Optional[dict]:
        """
        Check if email matches any configured filter.

        Args:
            email: Email data dictionary.

        Returns:
            Matching filter config or None.
        """
        for filter_config in self.filters:
            if self._matches_single_filter(email, filter_config):
                return filter_config
        return None

    def _matches_single_filter(self, email: dict[str, Any], filter_config: dict) -> bool:
        """
        Check if email matches a single filter.

        Args:
            email: Email data dictionary.
            filter_config: Filter configuration.

        Returns:
            True if email matches filter.
        """
        # Check sender patterns
        if "from" in filter_config:
            sender = email.get("sender", "").lower()
            matches_from = False
            for pattern in filter_config["from"]:
                if pattern.startswith("*@"):
                    # Wildcard domain
                    if sender.endswith(pattern[1:].lower()):
                        matches_from = True
                        break
                elif pattern.lower() == sender:
                    matches_from = True
                    break
            if not matches_from:
                return False

        # Check subject patterns
        if "subject_contains" in filter_config:
            subject = email.get("subject", "").lower()
            matches_subject = False
            for keyword in filter_config["subject_contains"]:
                if keyword.lower() in subject:
                    matches_subject = True
                    break
            if not matches_subject:
                return False

        # Check labels
        if "labels" in filter_config:
            email_labels = [l.upper() for l in email.get("labels", [])]
            matches_labels = False
            for label in filter_config["labels"]:
                if label.upper() in email_labels:
                    matches_labels = True
                    break
            if not matches_labels:
                return False

        return True

    def _create_email_task(
        self,
        email: dict[str, Any],
        filter_config: dict,
    ) -> Optional[Path]:
        """
        Create a task file from an email.

        Args:
            email: Email data dictionary.
            filter_config: Matched filter configuration.

        Returns:
            Path to created task file or None.
        """
        requires_approval = filter_config.get("requires_approval", False)

        # Build metadata
        metadata = {
            "source": f"gmail://message/{email['id']}",
            "source_type": "email",
            "status": "pending",
            "requires_approval": requires_approval,
            "email_id": email["id"],
            "thread_id": email.get("thread_id"),
            "sender": email["sender"],
            "sender_name": email.get("sender_name", ""),
            "subject": email["subject"],
            "received_at": email.get("received_at", datetime.now().isoformat()),
            "labels": email.get("labels", []),
            "has_attachments": email.get("has_attachments", False),
            "attachment_count": email.get("attachment_count", 0),
            "attachment_names": [a["filename"] for a in email.get("attachments", [])],
            "is_reply": email.get("is_reply", False),
        }

        # Build body content
        body_excerpt = email.get("body", email.get("snippet", ""))[:500]
        if len(email.get("body", "")) > 500:
            body_excerpt += "\n\n[... truncated, see full email in Gmail]"

        attachments_section = "None"
        if email.get("attachments"):
            attachments_section = "\n".join(
                f"- {a['filename']} ({a['size'] // 1024} KB)"
                for a in email["attachments"]
            )

        labels_str = ", ".join(email.get("labels", [])) or "None"

        body = f"""# Task: Process Email from {email.get('sender_name', email['sender'])}

A new email was detected matching your configured filters.

## Email Details

- **From**: {email.get('sender_name', '')} <{email['sender']}>
- **Subject**: {email['subject']}
- **Received**: {email.get('received_at', '')}
- **Thread ID**: {email.get('thread_id', 'N/A')}
- **Labels**: {labels_str}

## Body Excerpt

{body_excerpt}

## Attachments

{attachments_section}

## Requested Action

Process this email according to applicable Agent Skills.

## Filter Match

Matched filter: {filter_config.get('name', 'Custom filter')}
"""

        # Determine destination folder
        destination = "Pending_Approval" if requires_approval else "Needs_Action"

        # Create task file
        return create_task_file(
            metadata=metadata,
            body=body,
            vault_path=self.vault_path,
            destination_folder=destination,
        )

    def _ensure_ai_label(self) -> None:
        """Ensure AI-Processed label exists."""
        label_id = self.client.get_label_id("AI-Processed")
        if not label_id:
            label_id = self.client.create_label("AI-Processed")
        self._processed_label_id = label_id

    def _is_processed(self, email: dict[str, Any]) -> bool:
        """Check if email was already processed."""
        if self._processed_label_id:
            return self._processed_label_id in email.get("labels", [])
        return "AI-Processed" in [l.upper() for l in email.get("labels", [])]

    def _mark_processed(self, message_id: str) -> None:
        """Mark email as processed."""
        if self._processed_label_id:
            self.client.add_label(message_id, self._processed_label_id)

    def _save_checkpoint(
        self,
        history_id: Optional[str],
        processed_count: int,
    ) -> None:
        """
        Save watcher checkpoint.

        Args:
            history_id: Current Gmail history ID.
            processed_count: Total emails processed.
        """
        checkpoint = {
            "history_id": history_id,
            "processed_count": processed_count,
            "last_poll": datetime.now().isoformat(),
            "status": "running" if self.running else "stopped",
        }

        self.checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.checkpoint_path, "w") as f:
            yaml.dump(checkpoint, f, default_flow_style=False)

    def _load_checkpoint(self) -> Optional[dict]:
        """Load watcher checkpoint."""
        if not self.checkpoint_path.exists():
            return None

        try:
            with open(self.checkpoint_path) as f:
                return yaml.safe_load(f)
        except Exception as e:
            logger.warning(f"Failed to load checkpoint: {e}")
            return None

    def get_status(self) -> dict[str, Any]:
        """Get watcher status."""
        checkpoint = self._load_checkpoint() or {}
        return {
            "running": self.running,
            "last_poll": checkpoint.get("last_poll"),
            "history_id": checkpoint.get("history_id"),
            "processed_count": checkpoint.get("processed_count", 0),
            "poll_interval": self.poll_interval,
            "filters_count": len(self.filters),
        }
