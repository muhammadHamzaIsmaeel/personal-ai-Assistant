"""
Watcher modules for Personal AI Assistant.

Provides file system monitoring capabilities to detect
new files in the Inbox folder and create task files
in Needs_Action.

Exports:
- BaseWatcher: Abstract base class for watchers
- FileWatcher: File system watcher implementation
- GmailWatcher: Gmail email watcher (Silver Tier)
- WhatsAppWatcher: WhatsApp message watcher (Silver Tier)
- WatcherManager: Multi-watcher orchestration (Silver Tier)
- run_watchers: Convenience function to run multiple watchers
"""

from .base_watcher import BaseWatcher
from .file_watcher import FileWatcher
from .gmail_watcher import GmailWatcher
from .manager import WatcherManager, run_watchers
from .whatsapp_watcher import WhatsAppWatcher

__all__ = [
    "BaseWatcher",
    "FileWatcher",
    "GmailWatcher",
    "WhatsAppWatcher",
    "WatcherManager",
    "run_watchers",
]
