"""
Multi-watcher manager for Personal AI Assistant.

Provides orchestration of multiple watchers (file, gmail, whatsapp)
running simultaneously with health monitoring and graceful shutdown.
"""

import multiprocessing
import signal
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from ..utils.config import get_vault_path
from ..utils.logging_config import get_logger
from ..utils.vault import log_audit_event

logger = get_logger("watcher_manager")

# Watcher types and their module paths
WATCHER_REGISTRY = {
    "file": ("..watchers.file_watcher", "FileWatcher"),
    "gmail": ("..watchers.gmail_watcher", "GmailWatcher"),
    "whatsapp": ("..watchers.whatsapp_watcher", "WhatsAppWatcher"),
}


class WatcherProcess:
    """Wrapper for a watcher running in a subprocess."""

    def __init__(
        self,
        name: str,
        vault_path: Path,
        heartbeat_file: Path,
    ):
        self.name = name
        self.vault_path = vault_path
        self.heartbeat_file = heartbeat_file
        self.process: Optional[multiprocessing.Process] = None
        self.start_time: Optional[datetime] = None
        self.restart_count = 0
        self.max_restarts = 5
        self.restart_delay = 30  # seconds

    def start(self) -> bool:
        """Start the watcher process."""
        if self.process and self.process.is_alive():
            logger.warning(f"Watcher {self.name} already running")
            return False

        try:
            self.process = multiprocessing.Process(
                target=_run_watcher,
                args=(self.name, self.vault_path, self.heartbeat_file),
                name=f"watcher-{self.name}",
            )
            self.process.start()
            self.start_time = datetime.now()

            logger.info(f"Started watcher: {self.name} (PID: {self.process.pid})")
            return True

        except Exception as e:
            logger.error(f"Failed to start watcher {self.name}: {e}")
            return False

    def stop(self) -> None:
        """Stop the watcher process."""
        if self.process and self.process.is_alive():
            logger.info(f"Stopping watcher: {self.name}")

            # Send SIGTERM
            self.process.terminate()

            # Wait for graceful shutdown
            self.process.join(timeout=10)

            if self.process.is_alive():
                logger.warning(f"Force killing watcher: {self.name}")
                self.process.kill()
                self.process.join(timeout=5)

            logger.info(f"Watcher stopped: {self.name}")

    def is_alive(self) -> bool:
        """Check if the watcher process is alive."""
        return self.process is not None and self.process.is_alive()

    def is_healthy(self, stale_threshold: int = 300) -> bool:
        """
        Check if the watcher is healthy based on heartbeat.

        Args:
            stale_threshold: Seconds before heartbeat is considered stale.

        Returns:
            True if healthy, False otherwise.
        """
        if not self.is_alive():
            return False

        if not self.heartbeat_file.exists():
            return False

        try:
            mtime = self.heartbeat_file.stat().st_mtime
            age = time.time() - mtime
            return age < stale_threshold
        except Exception:
            return False

    def restart(self) -> bool:
        """Restart the watcher process."""
        if self.restart_count >= self.max_restarts:
            logger.error(
                f"Watcher {self.name} exceeded max restarts ({self.max_restarts})"
            )
            return False

        self.stop()
        time.sleep(self.restart_delay)
        self.restart_count += 1

        return self.start()


def _run_watcher(name: str, vault_path: Path, heartbeat_file: Path) -> None:
    """
    Run a watcher in a subprocess.

    This function is called in the child process.
    """
    import importlib
    import signal as sig

    # Set up signal handler for graceful shutdown
    shutdown_requested = False

    def handle_signal(signum, frame):
        nonlocal shutdown_requested
        shutdown_requested = True

    sig.signal(sig.SIGTERM, handle_signal)
    sig.signal(sig.SIGINT, handle_signal)

    try:
        # Import watcher class
        module_path, class_name = WATCHER_REGISTRY[name]
        module = importlib.import_module(module_path, package="src.watchers")
        watcher_class = getattr(module, class_name)

        # Create watcher instance
        watcher = watcher_class(vault_path=vault_path)

        # Start with heartbeat updates
        logger.info(f"Watcher {name} starting in subprocess")

        # Update heartbeat periodically
        def heartbeat_loop():
            while not shutdown_requested:
                heartbeat_file.write_text(datetime.now().isoformat())
                time.sleep(30)

        import threading
        heartbeat_thread = threading.Thread(target=heartbeat_loop, daemon=True)
        heartbeat_thread.start()

        # Run watcher
        watcher.start()

    except Exception as e:
        logger.exception(f"Watcher {name} error: {e}")


class WatcherManager:
    """
    Manager for running multiple watchers simultaneously.

    Provides health monitoring, restart on crash, and graceful shutdown.
    """

    def __init__(self, vault_path: Optional[Path] = None):
        """
        Initialize the watcher manager.

        Args:
            vault_path: Path to vault.
        """
        self.vault_path = vault_path or get_vault_path()
        self.watchers: dict[str, WatcherProcess] = {}
        self.running = False
        self.heartbeat_dir = self.vault_path / "Logs" / "watcher-state" / "heartbeats"
        self.heartbeat_dir.mkdir(parents=True, exist_ok=True)

    def add_watcher(self, name: str) -> None:
        """
        Add a watcher to manage.

        Args:
            name: Watcher name (file, gmail, whatsapp).
        """
        if name not in WATCHER_REGISTRY:
            raise ValueError(f"Unknown watcher type: {name}")

        heartbeat_file = self.heartbeat_dir / f"{name}.heartbeat"

        self.watchers[name] = WatcherProcess(
            name=name,
            vault_path=self.vault_path,
            heartbeat_file=heartbeat_file,
        )
        logger.info(f"Added watcher: {name}")

    def start_all(self) -> None:
        """Start all managed watchers."""
        for name, watcher in self.watchers.items():
            watcher.start()

        self.running = True

        log_audit_event(
            event_type="watcher_manager_started",
            target_id="manager",
            action="start",
            actor="system",
            details={"watchers": list(self.watchers.keys())},
            vault_path=self.vault_path,
        )

    def stop_all(self) -> None:
        """Stop all managed watchers."""
        self.running = False

        for name, watcher in self.watchers.items():
            watcher.stop()

        log_audit_event(
            event_type="watcher_manager_stopped",
            target_id="manager",
            action="stop",
            actor="system",
            details={"watchers": list(self.watchers.keys())},
            vault_path=self.vault_path,
        )

    def health_check(self) -> dict[str, Any]:
        """
        Check health of all watchers.

        Returns:
            Dictionary with health status for each watcher.
        """
        status = {}

        for name, watcher in self.watchers.items():
            status[name] = {
                "alive": watcher.is_alive(),
                "healthy": watcher.is_healthy(),
                "restart_count": watcher.restart_count,
                "start_time": watcher.start_time.isoformat() if watcher.start_time else None,
            }

        return status

    def restart_unhealthy(self) -> list[str]:
        """
        Restart any unhealthy watchers.

        Returns:
            List of watcher names that were restarted.
        """
        restarted = []

        for name, watcher in self.watchers.items():
            if not watcher.is_healthy():
                logger.warning(f"Watcher {name} unhealthy, attempting restart")
                if watcher.restart():
                    restarted.append(name)
                    log_audit_event(
                        event_type="watcher_restarted",
                        target_id=name,
                        action="restart",
                        actor="manager",
                        details={"restart_count": watcher.restart_count},
                        vault_path=self.vault_path,
                    )

        return restarted

    def run(self, health_check_interval: int = 60) -> None:
        """
        Run the watcher manager main loop.

        Starts all watchers and monitors their health.

        Args:
            health_check_interval: Seconds between health checks.
        """
        # Set up signal handlers
        def handle_shutdown(signum, frame):
            logger.info("Shutdown signal received")
            self.stop_all()

        signal.signal(signal.SIGTERM, handle_shutdown)
        signal.signal(signal.SIGINT, handle_shutdown)

        # Start all watchers
        self.start_all()

        logger.info(f"Watcher manager running with {len(self.watchers)} watchers")

        try:
            while self.running:
                time.sleep(health_check_interval)

                if not self.running:
                    break

                # Check health and restart if needed
                health = self.health_check()
                unhealthy = [n for n, s in health.items() if not s["healthy"]]

                if unhealthy:
                    logger.warning(f"Unhealthy watchers: {unhealthy}")
                    self.restart_unhealthy()

        except KeyboardInterrupt:
            logger.info("Keyboard interrupt received")

        finally:
            self.stop_all()
            logger.info("Watcher manager stopped")

    def get_status(self) -> dict[str, Any]:
        """
        Get manager status.

        Returns:
            Status dictionary.
        """
        return {
            "running": self.running,
            "watcher_count": len(self.watchers),
            "watchers": self.health_check(),
            "vault_path": str(self.vault_path),
        }


def run_watchers(
    watchers: list[str],
    vault_path: Optional[Path] = None,
    health_check_interval: int = 60,
) -> None:
    """
    Convenience function to run multiple watchers.

    Args:
        watchers: List of watcher names (file, gmail, whatsapp).
        vault_path: Path to vault.
        health_check_interval: Seconds between health checks.
    """
    manager = WatcherManager(vault_path=vault_path)

    for watcher in watchers:
        manager.add_watcher(watcher)

    manager.run(health_check_interval=health_check_interval)
