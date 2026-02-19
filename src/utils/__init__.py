"""
Utility modules for Personal AI Assistant.

Exports:
- config: Environment configuration loading
- logging_config: Logging setup with rotation
- vault: Vault operations (file parsing, state management)
"""

from .config import (
    get_log_level,
    get_max_file_size,
    get_vault_path,
    get_watch_interval,
    load_config,
)
from .logging_config import get_logger, setup_logging
from .vault import (
    create_task_from_file,
    ensure_vault_structure,
    get_vault_state,
    move_task_to_done,
    parse_task_file,
    update_dashboard,
    update_task_status,
    write_task_file,
)

__all__ = [
    # Config
    "load_config",
    "get_vault_path",
    "get_log_level",
    "get_watch_interval",
    "get_max_file_size",
    # Logging
    "setup_logging",
    "get_logger",
    # Vault
    "ensure_vault_structure",
    "create_task_from_file",
    "parse_task_file",
    "write_task_file",
    "update_task_status",
    "move_task_to_done",
    "get_vault_state",
    "update_dashboard",
]
