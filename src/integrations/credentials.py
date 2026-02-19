"""
Secure credential storage for Personal AI Assistant.

Uses keyring for OS-level secure storage (Windows Credential Manager,
macOS Keychain, Linux SecretService).
"""

import json
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Optional

import keyring

from ..utils.logging_config import get_logger

logger = get_logger("credentials")

# Service name for keyring storage
SERVICE_NAME = "personal-ai-assistant"


@dataclass
class OAuthCredential:
    """OAuth2 credential data structure."""

    service: str  # gmail, linkedin
    access_token: str
    refresh_token: str
    expires_at: str  # ISO format datetime
    scopes: list[str]
    created_at: str  # ISO format datetime
    last_refreshed: Optional[str] = None  # ISO format datetime


def store_credential(credential: OAuthCredential) -> bool:
    """
    Store OAuth credential securely in keyring.

    Args:
        credential: OAuthCredential to store.

    Returns:
        True if stored successfully, False otherwise.
    """
    try:
        key = f"{credential.service}_oauth"
        value = json.dumps(asdict(credential))
        keyring.set_password(SERVICE_NAME, key, value)
        logger.info(f"Stored credential for {credential.service}")
        return True
    except Exception as e:
        logger.error(f"Failed to store credential for {credential.service}: {e}")
        return False


def retrieve_credential(service: str) -> Optional[OAuthCredential]:
    """
    Retrieve OAuth credential from keyring.

    Args:
        service: Service name (gmail, linkedin).

    Returns:
        OAuthCredential if found, None otherwise.
    """
    try:
        key = f"{service}_oauth"
        value = keyring.get_password(SERVICE_NAME, key)

        if value is None:
            logger.debug(f"No credential found for {service}")
            return None

        data = json.loads(value)
        return OAuthCredential(**data)
    except Exception as e:
        logger.error(f"Failed to retrieve credential for {service}: {e}")
        return None


def delete_credential(service: str) -> bool:
    """
    Delete OAuth credential from keyring.

    Args:
        service: Service name (gmail, linkedin).

    Returns:
        True if deleted successfully, False otherwise.
    """
    try:
        key = f"{service}_oauth"
        keyring.delete_password(SERVICE_NAME, key)
        logger.info(f"Deleted credential for {service}")
        return True
    except keyring.errors.PasswordDeleteError:
        logger.debug(f"No credential to delete for {service}")
        return True
    except Exception as e:
        logger.error(f"Failed to delete credential for {service}: {e}")
        return False


def credential_exists(service: str) -> bool:
    """
    Check if credential exists for a service.

    Args:
        service: Service name (gmail, linkedin).

    Returns:
        True if credential exists, False otherwise.
    """
    try:
        key = f"{service}_oauth"
        value = keyring.get_password(SERVICE_NAME, key)
        return value is not None
    except Exception:
        return False


def is_credential_expired(credential: OAuthCredential, buffer_minutes: int = 5) -> bool:
    """
    Check if credential access token is expired or about to expire.

    Args:
        credential: OAuthCredential to check.
        buffer_minutes: Minutes before expiry to consider it expired.

    Returns:
        True if expired or about to expire, False otherwise.
    """
    try:
        expires_at = datetime.fromisoformat(credential.expires_at)
        buffer = buffer_minutes * 60  # Convert to seconds
        now = datetime.now()
        return (expires_at - now).total_seconds() < buffer
    except Exception as e:
        logger.error(f"Failed to check credential expiry: {e}")
        return True  # Assume expired on error


def update_access_token(
    service: str,
    new_access_token: str,
    new_expires_at: str,
) -> bool:
    """
    Update the access token for an existing credential.

    Args:
        service: Service name (gmail, linkedin).
        new_access_token: New access token.
        new_expires_at: New expiration time (ISO format).

    Returns:
        True if updated successfully, False otherwise.
    """
    credential = retrieve_credential(service)
    if credential is None:
        logger.error(f"Cannot update token - no credential found for {service}")
        return False

    credential.access_token = new_access_token
    credential.expires_at = new_expires_at
    credential.last_refreshed = datetime.now().isoformat()

    return store_credential(credential)


def list_stored_services() -> list[str]:
    """
    List all services with stored credentials.

    Returns:
        List of service names.
    """
    services = []
    for service in ["gmail", "linkedin"]:
        if credential_exists(service):
            services.append(service)
    return services


# ============================================================================
# Simple Key-Value Storage (for raw token data)
# ============================================================================


def store_raw_credential(key: str, value: str) -> bool:
    """
    Store a raw string credential in keyring.

    Args:
        key: Credential key/name.
        value: Credential value (string).

    Returns:
        True if stored successfully, False otherwise.
    """
    try:
        keyring.set_password(SERVICE_NAME, key, value)
        logger.debug(f"Stored raw credential: {key}")
        return True
    except Exception as e:
        logger.error(f"Failed to store raw credential {key}: {e}")
        return False


def retrieve_raw_credential(key: str) -> Optional[str]:
    """
    Retrieve a raw string credential from keyring.

    Args:
        key: Credential key/name.

    Returns:
        Credential value if found, None otherwise.
    """
    try:
        value = keyring.get_password(SERVICE_NAME, key)
        return value
    except Exception as e:
        logger.error(f"Failed to retrieve raw credential {key}: {e}")
        return None


def delete_raw_credential(key: str) -> bool:
    """
    Delete a raw credential from keyring.

    Args:
        key: Credential key/name.

    Returns:
        True if deleted, False otherwise.
    """
    try:
        keyring.delete_password(SERVICE_NAME, key)
        logger.debug(f"Deleted raw credential: {key}")
        return True
    except keyring.errors.PasswordDeleteError:
        return True
    except Exception as e:
        logger.error(f"Failed to delete raw credential {key}: {e}")
        return False
