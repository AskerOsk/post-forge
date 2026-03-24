"""Parser for Anthropic blog (anthropic.com/news)."""

from __future__ import annotations

from datetime import datetime

import feedparser
import structlog
from bs4 import BeautifulSoup

from src.exceptions import ParserError
from src.parsers.base import BaseParser
from src.storage.models import Article

logger = structlog.get_logger()

ANTHROPIC_RSS_URL = "https://www.anthropic.com/rss.xml"
ANTHROPIC_NEWS_URL = "https://www.anthropic.com/news"


class AnthropicParser(BaseParser):
    """Parse articles from Anthropic's blog."""

    source_name = "Anthropic"

    async def fetch_articles(self) -> list[Article]:
        """Fetch articles from Anthropic RSS feed, fallback to HTML."""
        try:
            return await self._parse_rss()
        except ParserError:
            logger.warning("rss_fallback_to_html", source=self.source_name)
            return await self._parse_html()

    async def _parse_rss(self) -> list[Article]:
        response = await self._fetch_with_retry(ANTHROPIC_RSS_URL)
        feed = feedparser.parse(response.text)

        if not feed.entries:
            raise ParserError("No entries found in Anthropic RSS feed")

        articles: list[Article] = []
        for entry in feed.entries:
            published_date = self._parse_date(entry)
            summary = entry.get("summary", "") or entry.get("description", "")
            if not summary and hasattr(entry, "content"):
                summary = entry.content[0].get("value", "")
            # Strip HTML tags from summary
            if summary:
                summary = BeautifulSoup(summary, "html.parser").get_text(
                    strip=True
                )
            articles.append(
                Article(
                    url=entry.get("link", ""),
                    title=entry.get("title", ""),
                    source=self.source_name,
                    content_summary=summary[:500],
                    published_date=published_date,
                    author=entry.get("author"),
                )
            )

        logger.info("articles_parsed", source=self.source_name, count=len(articles))
        return articles

    async def _parse_html(self) -> list[Article]:
        response = await self._fetch_with_retry(ANTHROPIC_NEWS_URL)
        soup = BeautifulSoup(response.text, "html.parser")

        articles: list[Article] = []
        for card in soup.select("a[href*='/news/']"):
            href = card.get("href", "")
            if not href or href == "/news" or href == "/news/":
                continue
            url = href if href.startswith("http") else f"https://www.anthropic.com{href}"
            title_el = card.select_one("h3, h2, [class*='title']")
            title = title_el.get_text(strip=True) if title_el else ""
            desc_el = card.select_one("p, [class*='desc'], [class*='summary']")
            summary = desc_el.get_text(strip=True) if desc_el else ""

            if title:
                articles.append(
                    Article(
                        url=url,
                        title=title,
                        source=self.source_name,
                        content_summary=summary[:500],
                    )
                )

        # Deduplicate by URL
        seen: set[str] = set()
        unique: list[Article] = []
        for a in articles:
            if a.url not in seen:
                seen.add(a.url)
                unique.append(a)

        logger.info(
            "articles_parsed_html", source=self.source_name, count=len(unique)
        )
        return unique

    @staticmethod
    def _parse_date(entry: dict) -> datetime | None:  # type: ignore[type-arg]
        if hasattr(entry, "published_parsed") and entry.published_parsed:
            from time import mktime

            return datetime.fromtimestamp(mktime(entry.published_parsed))
        return None
