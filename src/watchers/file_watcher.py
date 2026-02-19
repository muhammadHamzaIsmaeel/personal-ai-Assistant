"""
File System Watcher implementation.

Monitors the vault's Inbox folder for new files and creates
task files in Needs_Action when files are detected.

Uses the watchdog library for efficient cross-platform
file system event monitoring.
"""

from pathlib import Path
from typing import Optional

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer

from ..utils.config import get_max_file_size
from ..utils.vault import (
    create_task_from_file,
    should_ignore_file,
    update_dashboard,
)
from .base_watcher import BaseWatcher


class InboxEventHandler(FileSystemEventHandler):
    """
    Event handler for file system events in the Inbox folder.

    Creates task files in Needs_Action when new files are detected.
    """

    def __init__(self, watcher: "FileWatcher") -> None:
        """
        Initialize the event handler.

        Args:
            watcher: Parent FileWatcher instance.
        """
        super().__init__()
        self.watcher = watcher
        self.logger = watcher.logger

    def on_created(self, event: FileSystemEvent) -> None:
        """
        Handle file creation events.

        Args:
            event: File system event from watchdog.
        """
        if event.is_directory:
            self.logger.debug(f"Ignoring directory creation: {event.src_path}")
            return

        file_path = Path(event.src_path)
        self._process_new_file(file_path)

    def on_moved(self, event: FileSystemEvent) -> None:
        """
        Handle file move events (file moved into Inbox).

        Args:
            event: File system event from watchdog.
        """
        if event.is_directory:
            return

        # Only process if destination is in our watched folder
        dest_path = Path(event.dest_path)
        if self.watcher.inbox_path in dest_path.parents or dest_path.parent == self.watcher.inbox_path:
            self._process_new_file(dest_path)

    def _process_new_file(self, file_path: Path) -> None:
        """
        Process a newly detected file.

        Args:
            file_path: Path to the new file.
        """
        # Check if file should be ignored
        if should_ignore_file(file_path):
            self.logger.debug(f"Ignoring file: {file_path.name}")
            return

        # Check file size
        try:
            file_size = file_path.stat().st_size
            max_size = get_max_file_size()
            if file_size > max_size:
                self.logger.warning(
                    f"Skipping large file ({file_size} bytes > {max_size} max): {file_path.name}"
                )
                return
        except OSError as e:
            self.logger.error(f"Cannot stat file {file_path}: {e}")
            return

        self.logger.info(f"New file detected: {file_path.name}")

        try:
            # Create task file
            task_file = create_task_from_file(file_path, self.watcher.vault_path)
            self.logger.info(f"Created task: {task_file.name}")

            # Update dashboard
            update_dashboard(self.watcher.vault_path)
            self.logger.debug("Dashboard updated")

        except Exception as e:
            self.logger.error(f"Failed to create task for {file_path.name}: {e}")


class FileWatcher(BaseWatcher):
    """
    File system watcher for the vault's Inbox folder.

    Monitors for new files and creates corresponding task files
    in the Needs_Action folder.
    """

    def __init__(
        self,
        vault_path: Path,
        max_retries: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
    ) -> None:
        """
        Initialize the file watcher.

        Args:
            vault_path: Path to the Obsidian vault.
            max_retries: Maximum retry attempts for transient failures.
            base_delay: Initial delay in seconds for exponential backoff.
            max_delay: Maximum delay in seconds for exponential backoff.
        """
        super().__init__(vault_path, max_retries, base_delay, max_delay)
        self.inbox_path = self.vault_path / "Inbox"
        self._observer: Optional[Observer] = None
        self._event_handler: Optional[InboxEventHandler] = None

    def _setup(self) -> None:
        """Set up the watchdog observer."""
        # Ensure inbox folder exists
        self.inbox_path.mkdir(parents=True, exist_ok=True)

        # Create event handler and observer
        self._event_handler = InboxEventHandler(self)
        self._observer = Observer()
        self._observer.schedule(
            self._event_handler,
            str(self.inbox_path),
            recursive=False,  # Only watch Inbox, not subdirectories
        )

        self.logger.info(f"Watching folder: {self.inbox_path}")

    def _teardown(self) -> None:
        """Stop and clean up the watchdog observer."""
        if self._observer is not None:
            self._observer.stop()
            self._observer.join(timeout=5.0)
            self._observer = None
            self.logger.debug("Observer stopped")

    def _run_loop(self) -> None:
        """Run the watchdog observer loop."""
        if self._observer is None:
            raise RuntimeError("Observer not initialized")

        self._observer.start()
        self.logger.info("Watcher is running...")

        # Wait for shutdown signal
        while not self._shutdown_event.is_set():
            # Check observer health
            if not self._observer.is_alive():
                raise RuntimeError("Observer thread died unexpectedly")

            # Wait with timeout to allow checking shutdown event
            self._shutdown_event.wait(timeout=1.0)

        self.logger.debug("Shutdown event received, exiting loop")
