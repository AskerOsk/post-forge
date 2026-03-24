"""Telegram publisher via MCP server."""

from __future__ import annotations

import subprocess

import structlog

from src.exceptions import PublisherError
from src.publishers.base import BasePublisher
from src.storage.models import PublishResult

logger = structlog.get_logger()


class TelegramPublisher(BasePublisher):
    """Publish posts to Telegram via @iqai/mcp-telegram MCP server."""

    platform_name = "telegram"

    def __init__(
        self,
        bot_token: str,
        channel_id: str,
        dry_run: bool = False,
    ) -> None:
        super().__init__(dry_run=dry_run)
        self._bot_token = bot_token
        self._channel_id = channel_id
        self._process: subprocess.Popen[bytes] | None = None

    async def start_server(self) -> None:
        """Start the MCP Telegram server subprocess."""
        try:
            self._process = subprocess.Popen(
                ["npx", "-y", "@iqai/mcp-telegram"],
                env={
                    **dict(__import__("os").environ),
                    "TELEGRAM_BOT_TOKEN": self._bot_token,
                },
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            logger.info("mcp_telegram_started")
        except FileNotFoundError as exc:
            raise PublisherError(
                "npx not found — Node.js required for MCP servers"
            ) from exc

    async def publish(self, post_text: str, **kwargs: str) -> PublishResult:
        """Publish a message to Telegram channel.

        Uses httpx to call Telegram Bot API directly as a reliable fallback.
        MCP server integration can be added once the server is tested.
        """
        import httpx

        api_url = (
            f"https://api.telegram.org/bot{self._bot_token}/sendMessage"
        )
        payload = {
            "chat_id": self._channel_id,
            "text": post_text,
            "parse_mode": "HTML",
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(api_url, json=payload)
                data = response.json()

                if not data.get("ok"):
                    error_desc = data.get("description", "Unknown error")
                    raise PublisherError(
                        f"Telegram API error: {error_desc}"
                    )

                message_id = str(
                    data.get("result", {}).get("message_id", "")
                )
                logger.info(
                    "telegram_published",
                    channel=self._channel_id,
                    message_id=message_id,
                )
                return PublishResult(
                    platform=self.platform_name,
                    success=True,
                    message_id=message_id,
                )
        except httpx.HTTPError as exc:
            raise PublisherError(f"Telegram HTTP error: {exc}") from exc

    async def close(self) -> None:
        """Stop the MCP server process."""
        if self._process:
            self._process.terminate()
            self._process = None
            logger.info("mcp_telegram_stopped")
