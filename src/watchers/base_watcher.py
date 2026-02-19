"""
Abstract base class for watchers.

Provides common functionality for all watcher implementations:
- Start/stop lifecycle management
- Graceful shutdown on SIGTERM/SIGINT
- Exponential backoff retry logic for transient failures
- Logging integration
"""

import signal
import threading
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Optional

from ..utils.logging_config import get_logger


class BaseWatcher(ABC):
    """
    Abstract base class for file system watchers.

    Subclasses must implement:
    - _setup(): Initialize watcher-specific resources
    - _teardown(): Clean up watcher-specific resources
    - _process_event(event): Handle detected events
    """

    def __init__(
        self,
        vault_path: Path,
        max_retries: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
    ) -> None:
        """
        Initialize the base watcher.

        Args:
            vault_path: Path to the Obsidian vault.
            max_retries: Maximum retry attempts for transient failures.
            base_delay: Initial delay in seconds for exponential backoff.
            max_delay: Maximum delay in seconds for exponential backoff.
        """
        self.vault_path = Path(vault_path)
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay

        self.logger = get_logger(self.__class__.__name__)
        self._shutdown_event = threading.Event()
        self._running = False
        self._retry_count = 0

        # Register signal handlers
        self._setup_signal_handlers()

    def _setup_signal_handlers(self) -> None:
        """Set up graceful shutdown handlers for SIGTERM and SIGINT."""
        def signal_handler(signum: int, frame: Any) -> None:
            sig_name = signal.Signals(signum).name
            self.logger.info(f"Received {sig_name}, initiating graceful shutdown...")
            self.stop()

        # Only set handlers if we're in the main thread
        try:
            signal.signal(signal.SIGTERM, signal_handler)
            signal.signal(signal.SIGINT, signal_handler)
            self.logger.debug("Signal handlers registered")
        except ValueError:
            # Signal handlers can only be set in main thread
            self.logger.debug("Not in main thread, skipping signal handler setup")

    @abstractmethod
    def _setup(self) -> None:
        """
        Set up watcher-specific resources.

        Called once when the watcher starts.
        """
        pass

    @abstractmethod
    def _teardown(self) -> None:
        """
        Clean up watcher-specific resources.

        Called once when the watcher stops.
        """
        pass

    @abstractmethod
    def _run_loop(self) -> None:
        """
        Main watcher loop.

        Should check self._shutdown_event periodically and exit when set.
        """
        pass

    def start(self) -> None:
        """
        Start the watcher.

        Sets up resources and enters the main loop.
        Blocks until stop() is called or a signal is received.
        """
        if self._running:
            self.logger.warning("Watcher is already running")
            return

        self._running = True
        self._shutdown_event.clear()
        self._retry_count = 0

        self.logger.info(f"Starting watcher for vault: {self.vault_path}")

        try:
            self._setup()
            self._run_with_retry()
        except Exception as e:
            self.logger.error(f"Watcher failed: {e}")
            raise
        finally:
            self._teardown()
            self._running = False
            self.logger.info("Watcher stopped")

    def _run_with_retry(self) -> None:
        """Run the main loop with exponential backoff retry on failures."""
        while not self._shutdown_event.is_set():
            try:
                self._run_loop()
                # Reset retry count on successful iteration
                self._retry_count = 0
            except Exception as e:
                self._retry_count += 1
                if self._retry_count > self.max_retries:
                    self.logger.error(
                        f"Max retries ({self.max_retries}) exceeded, stopping watcher"
                    )
                    raise

                delay = self._calculate_backoff_delay()
                self.logger.warning(
                    f"Error in watcher loop (attempt {self._retry_count}/{self.max_retries}): {e}"
                )
                self.logger.info(f"Retrying in {delay:.1f} seconds...")

                # Wait with ability to be interrupted
                if self._shutdown_event.wait(timeout=delay):
                    break  # Shutdown requested during wait

    def _calculate_backoff_delay(self) -> float:
        """
        Calculate exponential backoff delay.

        Returns:
            Delay in seconds, capped at max_delay.
        """
        delay = self.base_delay * (2 ** (self._retry_count - 1))
        return min(delay, self.max_delay)

    def stop(self) -> None:
        """
        Stop the watcher gracefully.

        Signals the main loop to exit and waits for cleanup.
        """
        if not self._running:
            self.logger.warning("Watcher is not running")
            return

        self.logger.info("Stopping watcher...")
        self._shutdown_event.set()

    @property
    def is_running(self) -> bool:
        """Check if the watcher is currently running."""
        return self._running
