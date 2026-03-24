"""Tests for the base publisher."""


from src.exceptions import PublisherError
from src.publishers.base import BasePublisher
from src.storage.models import PublishResult


class SuccessPublisher(BasePublisher):
    platform_name = "test"

    async def publish(self, post_text: str, **kwargs: str) -> PublishResult:
        return PublishResult(
            platform=self.platform_name, success=True, message_id="123"
        )


class FailPublisher(BasePublisher):
    platform_name = "test"
    call_count = 0

    async def publish(self, post_text: str, **kwargs: str) -> PublishResult:
        self.call_count += 1
        raise PublisherError("transient failure")


class TestBasePublisher:
    async def test_dry_run_skips_actual_publish(self) -> None:
        pub = SuccessPublisher(dry_run=True)
        result = await pub.publish_with_retry("Hello world")
        assert result.success is True
        assert result.message_id == "dry-run"

    async def test_successful_publish(self) -> None:
        pub = SuccessPublisher()
        result = await pub.publish_with_retry("Hello world")
        assert result.success is True
        assert result.message_id == "123"

    async def test_retry_on_failure_returns_error_result(self) -> None:
        pub = FailPublisher()
        result = await pub.publish_with_retry("Hello world")
        assert result.success is False
        assert "transient failure" in (result.error or "")
        assert pub.call_count == 3  # MAX_RETRIES
