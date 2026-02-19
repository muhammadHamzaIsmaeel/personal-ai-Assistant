"""
Gmail API client for Personal AI Assistant.

Provides OAuth2 authentication, email fetching, labeling, and
history tracking for the Gmail watcher.
"""

import base64
import json
import time
from datetime import datetime
from email.utils import parseaddr
from pathlib import Path
from typing import Any, Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from ..utils.config import (
    get_gmail_client_id,
    get_gmail_client_secret,
    get_gmail_poll_interval,
    get_gmail_scopes,
    get_vault_path,
)
from ..utils.logging_config import get_logger
from .credentials import delete_raw_credential, retrieve_raw_credential, store_raw_credential

logger = get_logger("gmail_client")

# Default scopes for Gmail access
DEFAULT_SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.labels",
]

# Credential keys for keyring storage
GMAIL_TOKEN_KEY = "gmail_oauth_token"
GMAIL_REFRESH_KEY = "gmail_refresh_token"


class GmailClient:
    """
    Gmail API client with OAuth2 authentication.

    Handles authentication, token refresh, email fetching,
    labeling, and history tracking.
    """

    def __init__(
        self,
        credentials_path: Optional[Path] = None,
        token_path: Optional[Path] = None,
    ):
        """
        Initialize Gmail client.

        Args:
            credentials_path: Path to OAuth2 client credentials JSON.
            token_path: Path to store/load token (fallback if keyring unavailable).
        """
        self.credentials_path = credentials_path or Path("credentials/gmail_credentials.json")
        self.token_path = token_path or Path("credentials/gmail_token.json")
        self.service = None
        self.credentials: Optional[Credentials] = None
        self._history_id: Optional[str] = None

    def authenticate(self, force_reauth: bool = False) -> bool:
        """
        Authenticate with Gmail API using OAuth2.

        Attempts to load existing credentials from keyring first,
        then falls back to token file, finally initiates OAuth flow.

        Args:
            force_reauth: Force re-authentication even if valid credentials exist.

        Returns:
            True if authentication successful, False otherwise.
        """
        if not force_reauth:
            # Try to load from keyring first
            self.credentials = self._load_credentials_from_keyring()

            if not self.credentials:
                # Fallback to token file
                self.credentials = self._load_credentials_from_file()

        if self.credentials and self.credentials.valid:
            logger.info("Using existing valid credentials")
            self._build_service()
            return True

        if self.credentials and self.credentials.expired and self.credentials.refresh_token:
            logger.info("Refreshing expired credentials")
            if self._refresh_credentials():
                self._build_service()
                return True

        # Need to authenticate from scratch
        logger.info("Initiating OAuth2 flow")
        return self._run_oauth_flow()

    def _load_credentials_from_keyring(self) -> Optional[Credentials]:
        """Load credentials from keyring storage."""
        try:
            token_data = retrieve_raw_credential(GMAIL_TOKEN_KEY)
            if not token_data:
                return None

            data = json.loads(token_data)
            creds = Credentials(
                token=data.get("token"),
                refresh_token=data.get("refresh_token"),
                token_uri=data.get("token_uri"),
                client_id=data.get("client_id"),
                client_secret=data.get("client_secret"),
                scopes=data.get("scopes"),
            )
            logger.debug("Loaded credentials from keyring")
            return creds
        except Exception as e:
            logger.warning(f"Failed to load credentials from keyring: {e}")
            return None

    def _load_credentials_from_file(self) -> Optional[Credentials]:
        """Load credentials from token file (fallback)."""
        if not self.token_path.exists():
            return None

        try:
            creds = Credentials.from_authorized_user_file(
                str(self.token_path),
                DEFAULT_SCOPES,
            )
            logger.debug("Loaded credentials from token file")
            return creds
        except Exception as e:
            logger.warning(f"Failed to load credentials from file: {e}")
            return None

    def _save_credentials(self) -> None:
        """Save credentials to keyring and file."""
        if not self.credentials:
            return

        # Save to keyring
        try:
            token_data = json.dumps({
                "token": self.credentials.token,
                "refresh_token": self.credentials.refresh_token,
                "token_uri": self.credentials.token_uri,
                "client_id": self.credentials.client_id,
                "client_secret": self.credentials.client_secret,
                "scopes": list(self.credentials.scopes) if self.credentials.scopes else [],
            })
            store_raw_credential(GMAIL_TOKEN_KEY, token_data)
            logger.debug("Saved credentials to keyring")
        except Exception as e:
            logger.warning(f"Failed to save to keyring: {e}")

        # Save to file as backup
        try:
            self.token_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.token_path, "w") as f:
                f.write(self.credentials.to_json())
            logger.debug("Saved credentials to token file")
        except Exception as e:
            logger.warning(f"Failed to save to token file: {e}")

    def _refresh_credentials(self) -> bool:
        """
        Refresh expired credentials.

        Returns:
            True if refresh successful, False otherwise.
        """
        try:
            self.credentials.refresh(Request())
            self._save_credentials()
            logger.info("Credentials refreshed successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to refresh credentials: {e}")
            return False

    def _run_oauth_flow(self) -> bool:
        """
        Run OAuth2 authentication flow.

        Returns:
            True if authentication successful, False otherwise.
        """
        if not self.credentials_path.exists():
            # Try to create from environment variables
            client_id = get_gmail_client_id()
            client_secret = get_gmail_client_secret()

            if client_id and client_secret:
                self._create_credentials_file(client_id, client_secret)
            else:
                logger.error(
                    f"Credentials file not found: {self.credentials_path}. "
                    "Set GMAIL_CLIENT_ID and GMAIL_CLIENT_SECRET in .env"
                )
                return False

        try:
            flow = InstalledAppFlow.from_client_secrets_file(
                str(self.credentials_path),
                DEFAULT_SCOPES,
            )
            self.credentials = flow.run_local_server(
                port=0,
                success_message="Gmail authentication successful! You can close this window.",
            )
            self._save_credentials()
            self._build_service()
            logger.info("OAuth2 flow completed successfully")
            return True
        except Exception as e:
            logger.error(f"OAuth2 flow failed: {e}")
            return False

    def _create_credentials_file(self, client_id: str, client_secret: str) -> None:
        """Create credentials JSON from environment variables."""
        creds_data = {
            "installed": {
                "client_id": client_id,
                "client_secret": client_secret,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": ["http://localhost"],
            }
        }
        self.credentials_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.credentials_path, "w") as f:
            json.dump(creds_data, f, indent=2)
        logger.info(f"Created credentials file from environment: {self.credentials_path}")

    def _build_service(self) -> None:
        """Build Gmail API service."""
        self.service = build("gmail", "v1", credentials=self.credentials)
        logger.debug("Gmail API service built")

    def _ensure_service(self) -> bool:
        """Ensure service is initialized."""
        if self.service is None:
            return self.authenticate()
        return True

    # ========================================================================
    # Email Fetching (T022)
    # ========================================================================

    def fetch_emails(
        self,
        query: Optional[str] = None,
        label_ids: Optional[list[str]] = None,
        max_results: int = 10,
        include_spam_trash: bool = False,
    ) -> list[dict[str, Any]]:
        """
        Fetch emails matching criteria.

        Args:
            query: Gmail search query (e.g., "from:user@example.com").
            label_ids: List of label IDs to filter by.
            max_results: Maximum number of emails to return.
            include_spam_trash: Include spam and trash messages.

        Returns:
            List of email dictionaries with metadata and content.
        """
        if not self._ensure_service():
            return []

        try:
            # Build request parameters
            params = {
                "userId": "me",
                "maxResults": max_results,
                "includeSpamTrash": include_spam_trash,
            }
            if query:
                params["q"] = query
            if label_ids:
                params["labelIds"] = label_ids

            # Get message list
            results = self.service.users().messages().list(**params).execute()
            messages = results.get("messages", [])

            # Fetch full message details
            emails = []
            for msg in messages:
                email_data = self._fetch_email_details(msg["id"])
                if email_data:
                    emails.append(email_data)

            logger.info(f"Fetched {len(emails)} emails")
            return emails

        except HttpError as e:
            logger.error(f"Gmail API error: {e}")
            return []

    def _fetch_email_details(self, message_id: str) -> Optional[dict[str, Any]]:
        """Fetch full details for a single email."""
        try:
            message = (
                self.service.users()
                .messages()
                .get(userId="me", id=message_id, format="full")
                .execute()
            )

            headers = {h["name"].lower(): h["value"] for h in message.get("payload", {}).get("headers", [])}

            # Parse sender
            sender_full = headers.get("from", "")
            sender_name, sender_email = parseaddr(sender_full)

            # Get body
            body = self._extract_body(message.get("payload", {}))

            # Get attachments info
            attachments = self._get_attachments_info(message.get("payload", {}))

            return {
                "id": message_id,
                "thread_id": message.get("threadId"),
                "history_id": message.get("historyId"),
                "labels": message.get("labelIds", []),
                "sender": sender_email,
                "sender_name": sender_name or sender_email.split("@")[0],
                "subject": headers.get("subject", "(no subject)"),
                "date": headers.get("date", ""),
                "received_at": self._parse_internal_date(message.get("internalDate")),
                "snippet": message.get("snippet", ""),
                "body": body,
                "has_attachments": len(attachments) > 0,
                "attachment_count": len(attachments),
                "attachments": attachments,
                "is_reply": "re:" in headers.get("subject", "").lower(),
            }

        except HttpError as e:
            logger.error(f"Failed to fetch email {message_id}: {e}")
            return None

    def _extract_body(self, payload: dict) -> str:
        """Extract email body from payload."""
        if "body" in payload and payload["body"].get("data"):
            return base64.urlsafe_b64decode(payload["body"]["data"]).decode("utf-8", errors="replace")

        if "parts" in payload:
            for part in payload["parts"]:
                if part["mimeType"] == "text/plain":
                    if "body" in part and part["body"].get("data"):
                        return base64.urlsafe_b64decode(part["body"]["data"]).decode("utf-8", errors="replace")
                elif part["mimeType"] == "text/html":
                    # Fallback to HTML if no plain text
                    if "body" in part and part["body"].get("data"):
                        return base64.urlsafe_b64decode(part["body"]["data"]).decode("utf-8", errors="replace")

        return ""

    def _get_attachments_info(self, payload: dict) -> list[dict[str, Any]]:
        """Get attachment information from payload."""
        attachments = []

        def process_parts(parts):
            for part in parts:
                filename = part.get("filename")
                if filename and part.get("body", {}).get("attachmentId"):
                    attachments.append({
                        "filename": filename,
                        "mime_type": part.get("mimeType", "application/octet-stream"),
                        "size": part.get("body", {}).get("size", 0),
                        "attachment_id": part["body"]["attachmentId"],
                    })
                if "parts" in part:
                    process_parts(part["parts"])

        if "parts" in payload:
            process_parts(payload["parts"])

        return attachments

    def _parse_internal_date(self, internal_date: Optional[str]) -> str:
        """Parse Gmail internal date (milliseconds) to ISO format."""
        if not internal_date:
            return datetime.now().isoformat()
        try:
            timestamp = int(internal_date) / 1000
            return datetime.fromtimestamp(timestamp).isoformat()
        except (ValueError, TypeError):
            return datetime.now().isoformat()

    # ========================================================================
    # Email Labeling (T023)
    # ========================================================================

    def add_label(self, message_id: str, label_id: str) -> bool:
        """
        Add a label to an email.

        Args:
            message_id: Gmail message ID.
            label_id: Label ID to add.

        Returns:
            True if successful, False otherwise.
        """
        if not self._ensure_service():
            return False

        try:
            self.service.users().messages().modify(
                userId="me",
                id=message_id,
                body={"addLabelIds": [label_id]},
            ).execute()
            logger.debug(f"Added label {label_id} to message {message_id}")
            return True
        except HttpError as e:
            logger.error(f"Failed to add label: {e}")
            return False

    def remove_label(self, message_id: str, label_id: str) -> bool:
        """
        Remove a label from an email.

        Args:
            message_id: Gmail message ID.
            label_id: Label ID to remove.

        Returns:
            True if successful, False otherwise.
        """
        if not self._ensure_service():
            return False

        try:
            self.service.users().messages().modify(
                userId="me",
                id=message_id,
                body={"removeLabelIds": [label_id]},
            ).execute()
            logger.debug(f"Removed label {label_id} from message {message_id}")
            return True
        except HttpError as e:
            logger.error(f"Failed to remove label: {e}")
            return False

    def archive_message(self, message_id: str) -> bool:
        """
        Archive an email (remove INBOX label).

        Args:
            message_id: Gmail message ID.

        Returns:
            True if successful, False otherwise.
        """
        return self.remove_label(message_id, "INBOX")

    def create_label(self, label_name: str) -> Optional[str]:
        """
        Create a new Gmail label.

        Args:
            label_name: Name for the new label.

        Returns:
            Label ID if created, None otherwise.
        """
        if not self._ensure_service():
            return None

        try:
            label = self.service.users().labels().create(
                userId="me",
                body={
                    "name": label_name,
                    "labelListVisibility": "labelShow",
                    "messageListVisibility": "show",
                },
            ).execute()
            logger.info(f"Created label: {label_name} ({label['id']})")
            return label["id"]
        except HttpError as e:
            if e.resp.status == 409:
                # Label already exists, get its ID
                return self.get_label_id(label_name)
            logger.error(f"Failed to create label: {e}")
            return None

    def get_label_id(self, label_name: str) -> Optional[str]:
        """
        Get label ID by name.

        Args:
            label_name: Label name to find.

        Returns:
            Label ID if found, None otherwise.
        """
        if not self._ensure_service():
            return None

        try:
            results = self.service.users().labels().list(userId="me").execute()
            for label in results.get("labels", []):
                if label["name"].lower() == label_name.lower():
                    return label["id"]
            return None
        except HttpError as e:
            logger.error(f"Failed to list labels: {e}")
            return None

    # ========================================================================
    # History ID Tracking (T024)
    # ========================================================================

    def get_history_id(self) -> Optional[str]:
        """
        Get current history ID for incremental sync.

        Returns:
            Current history ID or None.
        """
        if not self._ensure_service():
            return None

        try:
            profile = self.service.users().getProfile(userId="me").execute()
            return profile.get("historyId")
        except HttpError as e:
            logger.error(f"Failed to get history ID: {e}")
            return None

    def get_history_changes(
        self,
        start_history_id: str,
        label_id: Optional[str] = None,
    ) -> tuple[list[dict[str, Any]], Optional[str]]:
        """
        Get message changes since a history ID.

        Args:
            start_history_id: History ID to start from.
            label_id: Optional label ID to filter changes.

        Returns:
            Tuple of (list of new message IDs, new history ID).
        """
        if not self._ensure_service():
            return [], None

        try:
            params = {
                "userId": "me",
                "startHistoryId": start_history_id,
            }
            if label_id:
                params["labelId"] = label_id

            results = self.service.users().history().list(**params).execute()
            history = results.get("history", [])

            new_messages = []
            for record in history:
                for msg_added in record.get("messagesAdded", []):
                    new_messages.append(msg_added["message"]["id"])

            new_history_id = results.get("historyId")
            logger.debug(f"History changes: {len(new_messages)} new messages")
            return new_messages, new_history_id

        except HttpError as e:
            if e.resp.status == 404:
                # History ID too old, need full sync
                logger.warning("History ID expired, full sync needed")
                return [], None
            logger.error(f"Failed to get history: {e}")
            return [], None

    def save_checkpoint(self, history_id: str, checkpoint_path: Path) -> None:
        """
        Save history ID checkpoint to file.

        Args:
            history_id: History ID to save.
            checkpoint_path: Path to checkpoint file.
        """
        checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        with open(checkpoint_path, "w") as f:
            json.dump({
                "history_id": history_id,
                "timestamp": datetime.now().isoformat(),
            }, f, indent=2)
        logger.debug(f"Saved checkpoint: {history_id}")

    def load_checkpoint(self, checkpoint_path: Path) -> Optional[str]:
        """
        Load history ID checkpoint from file.

        Args:
            checkpoint_path: Path to checkpoint file.

        Returns:
            History ID if found, None otherwise.
        """
        if not checkpoint_path.exists():
            return None

        try:
            with open(checkpoint_path) as f:
                data = json.load(f)
                return data.get("history_id")
        except Exception as e:
            logger.warning(f"Failed to load checkpoint: {e}")
            return None

    # ========================================================================
    # Utility Methods
    # ========================================================================

    def test_connection(self) -> bool:
        """
        Test Gmail API connection.

        Returns:
            True if connection successful, False otherwise.
        """
        if not self._ensure_service():
            return False

        try:
            profile = self.service.users().getProfile(userId="me").execute()
            logger.info(f"Connected to Gmail as: {profile.get('emailAddress')}")
            return True
        except HttpError as e:
            logger.error(f"Connection test failed: {e}")
            return False

    def get_email_address(self) -> Optional[str]:
        """Get authenticated user's email address."""
        if not self._ensure_service():
            return None

        try:
            profile = self.service.users().getProfile(userId="me").execute()
            return profile.get("emailAddress")
        except HttpError as e:
            logger.error(f"Failed to get email address: {e}")
            return None

    def revoke_credentials(self) -> bool:
        """
        Revoke stored credentials.

        Returns:
            True if revocation successful, False otherwise.
        """
        try:
            delete_raw_credential(GMAIL_TOKEN_KEY)
            if self.token_path.exists():
                self.token_path.unlink()
            self.credentials = None
            self.service = None
            logger.info("Gmail credentials revoked")
            return True
        except Exception as e:
            logger.error(f"Failed to revoke credentials: {e}")
            return False
