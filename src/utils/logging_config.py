"""
Logging configuration for Personal AI Assistant.

Provides rotating file handler and console logging with
configurable log levels. Logs are stored in the vault's
Logs directory for audit trail.
"""

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional

from .config import get_log_level, get_vault_path


def setup_logging(
    name: str = "personal_ai_assistant",
    log_dir: Optional[Path] = None,
    level: Optional[str] = None,
) -> logging.Logger:
    """
    Set up logging with both console and file handlers.

    Args:
        name: Logger name.
        log_dir: Directory for log files. Defaults to vault/Logs/.
        level: Logging level. Defaults to config value.

    Returns:
        Configured logger instance.
    """
    if log_dir is None:
        log_dir = get_vault_path() / "Logs"

    if level is None:
        level = get_log_level()

    # Ensure log directory exists
    log_dir.mkdir(parents=True, exist_ok=True)

    # Create logger
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, level))

    # Clear existing handlers
    logger.handlers.clear()

    # Create formatter
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(getattr(logging, level))
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # File handler with rotation
    log_file = log_dir / "watcher.log"
    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=10_000_000,  # 10MB
        backupCount=7,  # Keep 7 backup files
        encoding="utf-8",
    )
    file_handler.setLevel(getattr(logging, level))
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger


def get_logger(name: str = "personal_ai_assistant") -> logging.Logger:
    """
    Get or create a logger with the given name.

    Args:
        name: Logger name.

    Returns:
        Logger instance.
    """
    logger = logging.getLogger(name)
    if not logger.handlers:
        return setup_logging(name)
    return logger
