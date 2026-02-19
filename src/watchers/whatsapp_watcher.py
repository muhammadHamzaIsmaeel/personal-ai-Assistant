"""
WhatsApp Watcher for Personal AI Assistant.

Monitors WhatsApp chats via Node.js subprocess and creates tasks in the vault.
"""

import json
import os
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import yaml

from ..utils.config import (
    get_vault_path,
    get_whatsapp_monitored_chats,
    get_whatsapp_session_path,
)
from ..utils.logging_config import get_logger
from ..utils.vault import create_task_file, ensure_silver_tier_structure
from .base_watcher import BaseWatcher

logger = get_logger("whatsapp_watcher")


class WhatsAppWatcher(BaseWatcher):
    """
    WhatsApp message watcher that creates tasks from messages.

    Runs a Node.js subprocess with whatsapp-web.js and processes
    JSON output to create vault tasks.
    """

    def __init__(
        self,
        vault_path: Optional[Path] = None,
        node_script_path: Optional[Path] = None,
        monitored_chats: Optional[list[str]] = None,
    ):
        """
        Initialize WhatsApp watcher.

        Args:
            vault_path: Path to Obsidian vault.
            node_script_path: Path to WhatsApp Node.js script.
            monitored_chats: List of chat names to monitor.
        """
        self.vault_path = vault_path or get_vault_path()
        self.node_script_path = node_script_path or Path("whatsapp/index.js")
        self.monitored_chats = monitored_chats or get_whatsapp_monitored_chats()

        self.process: Optional[subprocess.Popen] = None
        self.running = False
        self.checkpoint_path = self.vault_path / "Logs" / "watcher-state" / "whatsapp.yaml"
        self._reader_thread: Optional[threading.Thread] = None
        self._processed_count = 0

        # Ensure vault structure
        ensure_silver_tier_structure(self.vault_path)

        logger.info(f"WhatsAppWatcher initialized: monitored_chats={self.monitored_chats}")

    def start(self) -> None:
        """Start the WhatsApp watcher Node.js subprocess."""
        logger.info("Starting WhatsApp watcher")

        # Verify Node.js script exists
        if not self.node_script_path.exists():
            raise FileNotFoundError(f"WhatsApp script not found: {self.node_script_path}")

        # Check if npm dependencies are installed
        node_modules = self.node_script_path.parent / "node_modules"
        if not node_modules.exists():
            logger.warning("node_modules not found. Run 'npm install' in whatsapp/ directory.")

        self.running = True

        # Set up signal handlers
        signal.signal(signal.SIGINT, self._handle_shutdown)
        signal.signal(signal.SIGTERM, self._handle_shutdown)

        try:
            self._start_subprocess()
            self._run_read_loop()
        except Exception as e:
            logger.exception(f"WhatsApp watcher error: {e}")
            raise
        finally:
            self.running = False
            self._stop_subprocess()
            logger.info("WhatsApp watcher stopped")

    def stop(self) -> None:
        """Stop the WhatsApp watcher."""
        logger.info("Stopping WhatsApp watcher")
        self.running = False
        self._stop_subprocess()

    def _handle_shutdown(self, signum, frame) -> None:
        """Handle shutdown signals gracefully."""
        logger.info(f"Received signal {signum}, shutting down")
        self.stop()

    def _start_subprocess(self) -> None:
        """Start the Node.js subprocess."""
        env = os.environ.copy()
        env["VAULT_PATH"] = str(self.vault_path)
        env["WHATSAPP_MONITORED_CHATS"] = ",".join(self.monitored_chats)
        env["WHATSAPP_SESSION_PATH"] = str(get_whatsapp_session_path())

        self.process = subprocess.Popen(
            ["node", str(self.node_script_path)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=str(self.node_script_path.parent),
            env=env,
            text=True,
            bufsize=1,
        )

        logger.info(f"Started WhatsApp subprocess (PID: {self.process.pid})")

        # Start stderr reader thread
        self._reader_thread = threading.Thread(target=self._read_stderr, daemon=True)
        self._reader_thread.start()

    def _stop_subprocess(self) -> None:
        """Stop the Node.js subprocess."""
        if self.process:
            try:
                self.process.terminate()
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
            except Exception as e:
                logger.warning(f"Error stopping subprocess: {e}")
            finally:
                self.process = None

    def _read_stderr(self) -> None:
        """Read stderr from subprocess in background thread."""
        if not self.process or not self.process.stderr:
            return

        try:
            for line in self.process.stderr:
                if line.strip():
                    logger.warning(f"WhatsApp stderr: {line.strip()}")
        except Exception as e:
            logger.warning(f"Stderr reader error: {e}")

    def _run_read_loop(self) -> None:
        """Run the main loop reading stdout from subprocess."""
        if not self.process or not self.process.stdout:
            raise RuntimeError("Subprocess not started")

        self._save_checkpoint(status="running")

        while self.running:
            try:
                line = self.process.stdout.readline()
                if not line:
                    # Process ended
                    if self.process.poll() is not None:
                        logger.warning(f"WhatsApp subprocess ended with code: {self.process.returncode}")
                        if self.running:
                            # Restart subprocess
                            logger.info("Restarting WhatsApp subprocess...")
                            time.sleep(5)
                            self._start_subprocess()
                    continue

                line = line.strip()
                if not line:
                    continue

                # Parse JSON message
                try:
                    data = json.loads(line)
                    self._handle_message(data)
                except json.JSONDecodeError:
                    logger.debug(f"Non-JSON output: {line[:100]}")

            except Exception as e:
                logger.error(f"Read loop error: {e}")
                if not self.running:
                    break
                time.sleep(1)

    def _handle_message(self, data: dict[str, Any]) -> None:
        """
        Handle a message from the Node.js subprocess.

        Args:
            data: Parsed JSON message data.
        """
        msg_type = data.get("type")

        if msg_type == "status":
            status = data.get("status")
            logger.info(f"WhatsApp status: {status}")
            self._save_checkpoint(status=status)

        elif msg_type == "qr":
            logger.info("QR code displayed for WhatsApp authentication")
            print("\n[WhatsApp] Scan the QR code above to authenticate\n")

        elif msg_type == "error":
            error = data.get("error")
            message = data.get("message", "")
            logger.error(f"WhatsApp error: {error} - {message}")

        elif msg_type == "config":
            logger.info(f"WhatsApp config: monitored_chats={data.get('monitored_chats')}")

        elif msg_type == "message":
            # New message received - create task
            self._create_message_task(data)

        elif msg_type == "message_sent":
            # Message we sent - log but don't create task
            logger.debug(f"Sent message to {data.get('chat_name')}")

    def _create_message_task(self, message_data: dict[str, Any]) -> Optional[Path]:
        """
        Create a task file from a WhatsApp message.

        Args:
            message_data: Message data from Node.js subprocess.

        Returns:
            Path to created task file or None.
        """
        msg_id = message_data.get("id", "unknown")
        chat_name = message_data.get("chat_name", "Unknown")
        sender_name = message_data.get("sender_name", "Unknown")
        body = message_data.get("body", "")

        logger.info(f"Processing message from {sender_name} in {chat_name}")

        # Build metadata
        metadata = {
            "source": f"whatsapp://message/{msg_id}",
            "source_type": "whatsapp",
            "status": "pending",
            "requires_approval": False,
            "message_id": msg_id,
            "chat_id": message_data.get("chat_id"),
            "chat_name": chat_name,
            "is_group": message_data.get("is_group", False),
            "sender_id": message_data.get("sender_id"),
            "sender_name": sender_name,
            "sender_number": message_data.get("sender_number"),
            "message_type": message_data.get("type", "text"),
            "has_media": message_data.get("has_media", False),
            "is_forwarded": message_data.get("is_forwarded", False),
            "received_at": datetime.fromtimestamp(
                message_data.get("timestamp", time.time())
            ).isoformat(),
        }

        # Media info
        if message_data.get("media"):
            metadata["media_filename"] = message_data["media"].get("filename")
            metadata["media_filepath"] = message_data["media"].get("filepath")
            metadata["media_mimetype"] = message_data["media"].get("mimetype")

        # Build body content
        body_excerpt = body[:500]
        if len(body) > 500:
            body_excerpt += "\n\n[... truncated]"

        media_section = "None"
        if message_data.get("media"):
            media = message_data["media"]
            media_section = f"- **Filename**: {media.get('filename')}\n- **Type**: {media.get('mimetype')}"

        quoted_section = ""
        if message_data.get("quoted_message"):
            quoted = message_data["quoted_message"]
            quoted_section = f"""
## Quoted Message

> {quoted.get('body', 'N/A')[:100]}
"""

        task_body = f"""# Task: Process WhatsApp Message from {sender_name}

A new WhatsApp message was received.

## Message Details

- **From**: {sender_name} ({message_data.get('sender_number', 'N/A')})
- **Chat**: {chat_name}
- **Group**: {'Yes' if message_data.get('is_group') else 'No'}
- **Received**: {metadata['received_at']}
- **Type**: {message_data.get('type', 'text')}

## Message Content

{body_excerpt}

## Media Attachments

{media_section}
{quoted_section}
## Requested Action

Process this message according to applicable Agent Skills.
"""

        try:
            task_path = create_task_file(
                metadata=metadata,
                body=task_body,
                vault_path=self.vault_path,
                destination_folder="Needs_Action",
            )

            self._processed_count += 1
            self._save_checkpoint(status="running")

            logger.info(f"Created task: {task_path.name}")
            return task_path

        except Exception as e:
            logger.error(f"Failed to create task: {e}")
            return None

    def _save_checkpoint(self, status: str) -> None:
        """
        Save watcher checkpoint.

        Args:
            status: Current watcher status.
        """
        checkpoint = {
            "status": status,
            "last_poll": datetime.now().isoformat(),
            "processed_count": self._processed_count,
            "monitored_chats": self.monitored_chats,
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
            "status": checkpoint.get("status", "unknown"),
            "last_poll": checkpoint.get("last_poll"),
            "processed_count": checkpoint.get("processed_count", 0),
            "monitored_chats": self.monitored_chats,
            "subprocess_pid": self.process.pid if self.process else None,
        }
