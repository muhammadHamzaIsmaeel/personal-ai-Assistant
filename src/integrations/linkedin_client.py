"""
LinkedIn API client for Personal AI Assistant.

Provides posting capabilities with rate limiting and human-like delays
for the LinkedIn posting skill.
"""

import random
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional

from ..utils.config import get_linkedin_rate_limit, get_vault_path
from ..utils.logging_config import get_logger
from ..utils.vault import log_audit_event
from .credentials import delete_credential, retrieve_credential, store_credential

logger = get_logger("linkedin_client")

# Credential keys
LINKEDIN_COOKIES_KEY = "linkedin_cookies"
LINKEDIN_LAST_POST_KEY = "linkedin_last_post"


class LinkedInRateLimitError(Exception):
    """Raised when rate limit is exceeded."""

    def __init__(self, wait_seconds: int):
        self.wait_seconds = wait_seconds
        super().__init__(f"Rate limit exceeded. Wait {wait_seconds} seconds.")


class LinkedInAuthError(Exception):
    """Raised when authentication fails."""

    pass


class LinkedInClient:
    """
    LinkedIn client for posting content.

    Uses cookie-based authentication and includes rate limiting
    and human-like delays to avoid detection.
    """

    def __init__(self, vault_path: Optional[Path] = None):
        """
        Initialize LinkedIn client.

        Args:
            vault_path: Path to vault for audit logging.
        """
        self.vault_path = vault_path or get_vault_path()
        self.rate_limit_seconds = get_linkedin_rate_limit()
        self._api = None
        self._last_post_time: Optional[datetime] = None

        # Load last post time from storage
        self._load_last_post_time()

    def authenticate(self, username: str, password: str) -> bool:
        """
        Authenticate with LinkedIn using username/password.

        Note: This requires the linkedin-api library which uses
        cookie-based authentication. Credentials are stored securely.

        Args:
            username: LinkedIn username (email).
            password: LinkedIn password.

        Returns:
            True if authentication successful.
        """
        try:
            from linkedin_api import Linkedin

            # Add human-like delay
            self._human_delay()

            self._api = Linkedin(username, password)

            # Store cookies for later use
            self._save_cookies()

            logger.info("LinkedIn authentication successful")
            return True

        except Exception as e:
            logger.error(f"LinkedIn authentication failed: {e}")
            raise LinkedInAuthError(str(e))

    def authenticate_with_cookies(self) -> bool:
        """
        Authenticate using stored cookies.

        Returns:
            True if authentication successful.
        """
        cookies = self._load_cookies()
        if not cookies:
            logger.warning("No stored cookies found")
            return False

        try:
            from linkedin_api import Linkedin

            # Create client with stored cookies
            self._api = Linkedin("", "", cookies=cookies)

            # Verify by fetching profile
            profile = self._api.get_profile()
            if profile:
                logger.info("LinkedIn cookie authentication successful")
                return True

            return False

        except Exception as e:
            logger.error(f"LinkedIn cookie auth failed: {e}")
            return False

    def _save_cookies(self) -> None:
        """Save session cookies to keyring."""
        if self._api and hasattr(self._api, "client"):
            try:
                import json
                cookies = dict(self._api.client.cookies)
                store_credential(LINKEDIN_COOKIES_KEY, json.dumps(cookies))
                logger.debug("Saved LinkedIn cookies")
            except Exception as e:
                logger.warning(f"Failed to save cookies: {e}")

    def _load_cookies(self) -> Optional[dict]:
        """Load session cookies from keyring."""
        try:
            import json
            cookies_json = retrieve_credential(LINKEDIN_COOKIES_KEY)
            if cookies_json:
                return json.loads(cookies_json)
            return None
        except Exception as e:
            logger.warning(f"Failed to load cookies: {e}")
            return None

    def _load_last_post_time(self) -> None:
        """Load last post time from storage."""
        try:
            last_post = retrieve_credential(LINKEDIN_LAST_POST_KEY)
            if last_post:
                self._last_post_time = datetime.fromisoformat(last_post)
        except Exception as e:
            logger.debug(f"No last post time found: {e}")
            self._last_post_time = None

    def _save_last_post_time(self) -> None:
        """Save last post time to storage."""
        try:
            now = datetime.now()
            store_credential(LINKEDIN_LAST_POST_KEY, now.isoformat())
            self._last_post_time = now
        except Exception as e:
            logger.warning(f"Failed to save last post time: {e}")

    def _check_rate_limit(self) -> None:
        """
        Check if rate limit allows posting.

        Raises:
            LinkedInRateLimitError: If rate limit exceeded.
        """
        if self._last_post_time is None:
            return

        elapsed = (datetime.now() - self._last_post_time).total_seconds()
        if elapsed < self.rate_limit_seconds:
            wait_seconds = int(self.rate_limit_seconds - elapsed)
            raise LinkedInRateLimitError(wait_seconds)

    def _human_delay(self, min_seconds: float = 2.0, max_seconds: float = 5.0) -> None:
        """
        Add human-like random delay.

        Args:
            min_seconds: Minimum delay.
            max_seconds: Maximum delay.
        """
        delay = random.uniform(min_seconds, max_seconds)
        logger.debug(f"Human delay: {delay:.2f}s")
        time.sleep(delay)

    def can_post(self) -> tuple[bool, Optional[int]]:
        """
        Check if posting is allowed based on rate limit.

        Returns:
            Tuple of (can_post, seconds_until_allowed or None).
        """
        if self._last_post_time is None:
            return True, None

        elapsed = (datetime.now() - self._last_post_time).total_seconds()
        if elapsed >= self.rate_limit_seconds:
            return True, None

        wait_seconds = int(self.rate_limit_seconds - elapsed)
        return False, wait_seconds

    def post_text(
        self,
        content: str,
        visibility: str = "PUBLIC",
    ) -> dict[str, Any]:
        """
        Post text content to LinkedIn.

        Args:
            content: Text content to post.
            visibility: Post visibility (PUBLIC, CONNECTIONS, LOGGED_IN).

        Returns:
            Dictionary with post result.

        Raises:
            LinkedInRateLimitError: If rate limit exceeded.
            LinkedInAuthError: If not authenticated.
        """
        if not self._api:
            raise LinkedInAuthError("Not authenticated")

        # Check rate limit
        self._check_rate_limit()

        # Add human-like delay
        self._human_delay()

        try:
            # Post content
            result = self._api.post(content)

            # Update last post time
            self._save_last_post_time()

            # Log to audit
            log_audit_event(
                event_type="linkedin_post_success",
                target_id=str(result.get("id", "unknown")),
                action="post_text",
                actor="system",
                details={
                    "content_length": len(content),
                    "visibility": visibility,
                },
                vault_path=self.vault_path,
            )

            logger.info(f"LinkedIn post successful: {content[:50]}...")

            return {
                "success": True,
                "post_id": result.get("id"),
                "posted_at": datetime.now().isoformat(),
                "content_preview": content[:100],
            }

        except Exception as e:
            # Log failure to audit
            log_audit_event(
                event_type="linkedin_post_failed",
                target_id="unknown",
                action="post_text",
                actor="system",
                details={
                    "error": str(e),
                    "content_length": len(content),
                },
                vault_path=self.vault_path,
            )

            logger.error(f"LinkedIn post failed: {e}")
            raise

    def get_profile(self) -> Optional[dict[str, Any]]:
        """
        Get current user's profile.

        Returns:
            Profile dictionary or None.
        """
        if not self._api:
            return None

        try:
            self._human_delay(1.0, 2.0)
            return self._api.get_profile()
        except Exception as e:
            logger.error(f"Failed to get profile: {e}")
            return None

    def test_connection(self) -> bool:
        """
        Test LinkedIn connection.

        Returns:
            True if connected and authenticated.
        """
        profile = self.get_profile()
        if profile:
            logger.info(f"Connected as: {profile.get('firstName', '')} {profile.get('lastName', '')}")
            return True
        return False

    def revoke_credentials(self) -> bool:
        """
        Revoke stored LinkedIn credentials.

        Returns:
            True if successful.
        """
        try:
            delete_credential(LINKEDIN_COOKIES_KEY)
            delete_credential(LINKEDIN_LAST_POST_KEY)
            self._api = None
            self._last_post_time = None
            logger.info("LinkedIn credentials revoked")
            return True
        except Exception as e:
            logger.error(f"Failed to revoke credentials: {e}")
            return False


def create_linkedin_post_handler(vault_path: Optional[Path] = None):
    """
    Create a handler function for LinkedIn posting (for orchestrator).

    Args:
        vault_path: Path to vault.

    Returns:
        Handler function for the orchestrator.
    """
    def handler(task_data: dict[str, Any], vp: Path) -> bool:
        """Handle LinkedIn post action."""
        metadata = task_data.get("metadata", {})
        body = task_data.get("body", "")

        # Extract post content from task
        # Look for content between specific markers or use body
        content = body

        # Try to find post content section
        if "## Post Content" in body:
            start = body.find("## Post Content")
            end = body.find("##", start + 1)
            if end == -1:
                end = len(body)
            content = body[start + len("## Post Content"):end].strip()

        if not content:
            logger.error("No content found in task for LinkedIn post")
            return False

        try:
            client = LinkedInClient(vault_path=vp)

            # Try cookie auth first
            if not client.authenticate_with_cookies():
                logger.error("LinkedIn authentication required. Run: pai linkedin auth")
                return False

            result = client.post_text(content)
            return result.get("success", False)

        except LinkedInRateLimitError as e:
            logger.warning(f"LinkedIn rate limit: wait {e.wait_seconds}s")
            return False

        except Exception as e:
            logger.error(f"LinkedIn post handler error: {e}")
            return False

    return handler
