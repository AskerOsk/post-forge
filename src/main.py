"""PostForge entrypoint."""

from __future__ import annotations

import argparse
import asyncio
import sys

import structlog

from src.agent import PostForgeAgent
from src.config import get_settings
from src.logging import setup_logging

logger = structlog.get_logger()


async def run_pipeline(dry_run: bool = False) -> None:
    """Run the PostForge pipeline once."""
    settings = get_settings()
    setup_logging(settings.log_level)

    agent = PostForgeAgent(settings=settings, dry_run=dry_run)
    try:
        await agent.initialize()
        result = await agent.run()

        logger.info(
            "pipeline_summary",
            found=result.articles_found,
            new=result.articles_new,
            approved=result.articles_approved,
            telegram=result.telegram_published,
            linkedin=result.linkedin_published,
            errors=len(result.errors),
        )

        if result.errors:
            for error in result.errors:
                logger.warning("pipeline_error", detail=error)

    finally:
        await agent.close()


def main() -> None:
    """CLI entrypoint."""
    parser = argparse.ArgumentParser(
        description="PostForge — AI news content pipeline"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview what would be published without actually sending",
    )
    args = parser.parse_args()

    try:
        asyncio.run(run_pipeline(dry_run=args.dry_run))
    except KeyboardInterrupt:
        logger.info("pipeline_interrupted")
        sys.exit(0)


if __name__ == "__main__":
    main()
