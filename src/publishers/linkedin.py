"""LinkedIn publisher via API."""

from __future__ import annotations

import structlog

from src.exceptions import PublisherError
from src.publishers.base import BasePublisher
from src.storage.models import PublishResult

logger = structlog.get_logger()


class LinkedInPublisher(BasePublisher):
    """Publish posts to LinkedIn.

    Uses LinkedIn API directly. MCP server integration can be added
    once linkedin-mcpserver is tested.
    """

    platform_name = "linkedin"

    def __init__(
        self,
        access_token: str,
        person_id: str,
        dry_run: bool = False,
    ) -> None:
        super().__init__(dry_run=dry_run)
        self._access_token = access_token
        self._person_id = person_id

    async def publish(self, post_text: str, **kwargs: str) -> PublishResult:
        """Publish a post to LinkedIn."""
        import httpx

        api_url = "https://api.linkedin.com/v2/ugcPosts"
        headers = {
            "Authorization": f"Bearer {self._access_token}",
            "Content-Type": "application/json",
            "X-Restli-Protocol-Version": "2.0.0",
        }
        payload = {
            "author": f"urn:li:person:{self._person_id}",
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {"text": post_text},
                    "shareMediaCategory": "NONE",
                }
            },
            "visibility": {
                "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
            },
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    api_url, json=payload, headers=headers
                )

                if response.status_code == 401:
                    raise PublisherError("LinkedIn auth failed — token expired?")
                if response.status_code == 429:
                    raise PublisherError("LinkedIn rate limit exceeded")
                if response.status_code >= 400:
                    raise PublisherError(
                        f"LinkedIn API error {response.status_code}: "
                        f"{response.text}"
                    )

                data = response.json()
                post_id = data.get("id", "")
                logger.info("linkedin_published", post_id=post_id)
                return PublishResult(
                    platform=self.platform_name,
                    success=True,
                    message_id=str(post_id),
                )
        except httpx.HTTPError as exc:
            raise PublisherError(f"LinkedIn HTTP error: {exc}") from exc
