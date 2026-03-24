"""Tests for the Telegram publisher."""

import httpx
import pytest
import respx

from src.exceptions import PublisherError
from src.publishers.telegram import TelegramPublisher


class TestTelegramPublisher:
    async def test_successful_publish(self) -> None:
        pub = TelegramPublisher(
            bot_token="test-token", channel_id="@testchannel"
        )
        with respx.mock:
            respx.post(
                "https://api.telegram.org/bottest-token/sendMessage"
            ).mock(
                return_value=httpx.Response(
                    200,
                    json={"ok": True, "result": {"message_id": 42}},
                )
            )
            result = await pub.publish("Hello world")

        assert result.success is True
        assert result.message_id == "42"

    async def test_api_error(self) -> None:
        pub = TelegramPublisher(
            bot_token="test-token", channel_id="@testchannel"
        )
        with respx.mock:
            respx.post(
                "https://api.telegram.org/bottest-token/sendMessage"
            ).mock(
                return_value=httpx.Response(
                    200,
                    json={
                        "ok": False,
                        "description": "Bad Request: chat not found",
                    },
                )
            )
            with pytest.raises(PublisherError, match="chat not found"):
                await pub.publish("Hello world")

    async def test_dry_run(self) -> None:
        pub = TelegramPublisher(
            bot_token="test-token",
            channel_id="@testchannel",
            dry_run=True,
        )
        result = await pub.publish_with_retry("Hello world")
        assert result.success is True
        assert result.message_id == "dry-run"

    async def test_platform_name(self) -> None:
        pub = TelegramPublisher(
            bot_token="test-token", channel_id="@testchannel"
        )
        assert pub.platform_name == "telegram"
