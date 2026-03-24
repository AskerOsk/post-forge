"""Tests for the LinkedIn publisher."""

import httpx
import pytest
import respx

from src.exceptions import PublisherError
from src.publishers.linkedin import LinkedInPublisher


class TestLinkedInPublisher:
    async def test_successful_publish(self) -> None:
        pub = LinkedInPublisher(
            access_token="test-token", person_id="abc123"
        )
        with respx.mock:
            respx.post("https://api.linkedin.com/v2/ugcPosts").mock(
                return_value=httpx.Response(
                    201,
                    json={"id": "urn:li:share:12345"},
                )
            )
            result = await pub.publish("Professional post content")

        assert result.success is True
        assert result.message_id == "urn:li:share:12345"

    async def test_auth_failure(self) -> None:
        pub = LinkedInPublisher(
            access_token="expired-token", person_id="abc123"
        )
        with respx.mock:
            respx.post("https://api.linkedin.com/v2/ugcPosts").mock(
                return_value=httpx.Response(401, json={"message": "Unauthorized"})
            )
            with pytest.raises(PublisherError, match="auth failed"):
                await pub.publish("Post content")

    async def test_rate_limit(self) -> None:
        pub = LinkedInPublisher(
            access_token="test-token", person_id="abc123"
        )
        with respx.mock:
            respx.post("https://api.linkedin.com/v2/ugcPosts").mock(
                return_value=httpx.Response(429, json={"message": "Rate limited"})
            )
            with pytest.raises(PublisherError, match="rate limit"):
                await pub.publish("Post content")

    async def test_dry_run(self) -> None:
        pub = LinkedInPublisher(
            access_token="test-token",
            person_id="abc123",
            dry_run=True,
        )
        result = await pub.publish_with_retry("Post content")
        assert result.success is True
        assert result.message_id == "dry-run"

    async def test_platform_name(self) -> None:
        pub = LinkedInPublisher(
            access_token="test-token", person_id="abc123"
        )
        assert pub.platform_name == "linkedin"
