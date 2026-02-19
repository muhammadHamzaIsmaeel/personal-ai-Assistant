"""
Configuration module for Personal AI Assistant.

Loads environment variables from .env file and provides
typed configuration values for the application.
"""

import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv


def load_config(env_path: Optional[Path] = None) -> None:
    """
    Load configuration from .env file.

    Args:
        env_path: Optional path to .env file. If not provided,
                  searches in current directory and parent directories.
    """
    if env_path:
        load_dotenv(env_path)
    else:
        load_dotenv()


def get_vault_path() -> Path:
    """
    Get the path to the Obsidian vault.

    Returns:
        Path object pointing to the vault directory.
    """
    vault_path = os.getenv("VAULT_PATH", "./personal-ai-assistant-vault")
    return Path(vault_path).resolve()


def get_log_level() -> str:
    """
    Get the configured logging level.

    Returns:
        Logging level string (DEBUG, INFO, WARNING, ERROR).
    """
    return os.getenv("LOG_LEVEL", "INFO").upper()


def get_watch_interval() -> float:
    """
    Get the watcher polling interval in seconds.

    Returns:
        Polling interval as float.
    """
    return float(os.getenv("WATCH_INTERVAL", "1.0"))


def get_max_file_size() -> int:
    """
    Get the maximum file size to process in bytes.

    Returns:
        Maximum file size in bytes.
    """
    return int(os.getenv("MAX_FILE_SIZE", "104857600"))  # 100MB default


# ============================================================================
# Silver Tier Configuration
# ============================================================================


def get_gmail_credentials_path() -> Path:
    """
    Get the path to Gmail OAuth credentials file.

    Returns:
        Path to credentials.json file.
    """
    return Path(os.getenv("GMAIL_CREDENTIALS_PATH", "./credentials/gmail_credentials.json"))


def get_gmail_client_id() -> Optional[str]:
    """
    Get Gmail OAuth client ID.

    Returns:
        Client ID or None if not set.
    """
    return os.getenv("GMAIL_CLIENT_ID")


def get_gmail_client_secret() -> Optional[str]:
    """
    Get Gmail OAuth client secret.

    Returns:
        Client secret or None if not set.
    """
    return os.getenv("GMAIL_CLIENT_SECRET")


def get_gmail_scopes() -> list[str]:
    """
    Get Gmail API scopes.

    Returns:
        List of OAuth scopes.
    """
    default_scopes = [
        "https://www.googleapis.com/auth/gmail.readonly",
        "https://www.googleapis.com/auth/gmail.modify",
        "https://www.googleapis.com/auth/gmail.labels",
    ]
    scopes_env = os.getenv("GMAIL_SCOPES", "")
    if scopes_env:
        return [s.strip() for s in scopes_env.split(",") if s.strip()]
    return default_scopes


def get_gmail_filters() -> list[dict]:
    """
    Get Gmail email filters configuration.

    Filters are configured via GMAIL_FILTERS_JSON environment variable
    or default filters are returned.

    Returns:
        List of filter configuration dictionaries.
    """
    import json

    filters_json = os.getenv("GMAIL_FILTERS_JSON", "")
    if filters_json:
        try:
            return json.loads(filters_json)
        except json.JSONDecodeError:
            pass

    # Default filters
    return [
        {
            "name": "Important Emails",
            "labels": ["IMPORTANT"],
            "requires_approval": False,
        },
        {
            "name": "Urgent Emails",
            "labels": ["URGENT"],
            "requires_approval": True,
        },
    ]


def get_gmail_poll_interval() -> int:
    """
    Get Gmail polling interval in seconds.

    Returns:
        Polling interval in seconds (default: 60).
    """
    return int(os.getenv("GMAIL_POLL_INTERVAL", "60"))


def get_gmail_processed_label() -> str:
    """
    Get the Gmail label to apply to processed emails.

    Returns:
        Label name (default: AI-Processed).
    """
    return os.getenv("GMAIL_PROCESSED_LABEL", "AI-Processed")


def get_whatsapp_session_path() -> Path:
    """
    Get the path to WhatsApp session storage.

    Returns:
        Path to session directory.
    """
    return Path(os.getenv("WHATSAPP_SESSION_PATH", "./.wwebjs_auth"))


def get_whatsapp_monitored_chats() -> list[str]:
    """
    Get list of WhatsApp chats to monitor.

    Returns:
        List of chat names to monitor.
    """
    chats = os.getenv("WHATSAPP_MONITORED_CHATS", "")
    return [c.strip() for c in chats.split(",") if c.strip()]


def get_mcp_server_port() -> int:
    """
    Get MCP server port.

    Returns:
        Port number (default: 3000).
    """
    return int(os.getenv("MCP_SERVER_PORT", "3000"))


def get_mcp_transport() -> str:
    """
    Get MCP transport type.

    Returns:
        Transport type: 'stdio' or 'sse'.
    """
    return os.getenv("MCP_TRANSPORT", "stdio")


def get_linkedin_rate_limit() -> int:
    """
    Get LinkedIn rate limit in seconds between posts.

    Returns:
        Minimum seconds between posts (default: 3600 = 1 hour).
    """
    return int(os.getenv("LINKEDIN_RATE_LIMIT", "3600"))


def get_approval_timeout_hours() -> int:
    """
    Get approval timeout in hours.

    Returns:
        Hours before approval expires (default: 24).
    """
    return int(os.getenv("APPROVAL_TIMEOUT_HOURS", "24"))


def get_approval_reminder_hours() -> int:
    """
    Get approval reminder interval in hours.

    Returns:
        Hours before sending reminder (default: 12).
    """
    return int(os.getenv("APPROVAL_REMINDER_HOURS", "12"))


def get_scheduler_db_path() -> Path:
    """
    Get path to scheduler database.

    Returns:
        Path to SQLite database file.
    """
    return Path(os.getenv("SCHEDULER_DB_PATH", "./.scheduler/jobs.db"))


# Load config on module import
load_config()
