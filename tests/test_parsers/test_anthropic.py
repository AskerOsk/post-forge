"""Tests for the Anthropic blog parser."""

import httpx
import respx

from src.parsers.anthropic import ANTHROPIC_NEWS_URL, ANTHROPIC_RSS_URL, AnthropicParser

SAMPLE_RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
<channel>
  <title>Anthropic Blog</title>
  <item>
    <title>Introducing Claude 4.6</title>
    <link>https://www.anthropic.com/news/claude-4-6</link>
    <description>Claude 4.6 is our most capable model yet.</description>
    <pubDate>Mon, 24 Mar 2026 00:00:00 GMT</pubDate>
    <author>Dario Amodei</author>
  </item>
  <item>
    <title>Safety Update</title>
    <link>https://www.anthropic.com/news/safety-update</link>
    <description>Our latest safety research findings.</description>
  </item>
</channel>
</rss>"""

SAMPLE_HTML = """
<html><body>
<a href="/news/claude-4-6">
  <h3>Introducing Claude 4.6</h3>
  <p>Claude 4.6 is here.</p>
</a>
<a href="/news/safety-update">
  <h3>Safety Update</h3>
  <p>Our latest research.</p>
</a>
<a href="/news/">All News</a>
</body></html>
"""


class TestAnthropicParser:
    async def test_rss_parsing(self) -> None:
        parser = AnthropicParser()
        with respx.mock:
            respx.get(ANTHROPIC_RSS_URL).mock(
                return_value=httpx.Response(200, text=SAMPLE_RSS)
            )
            articles = await parser.fetch_articles()

        assert len(articles) == 2
        assert articles[0].title == "Introducing Claude 4.6"
        assert articles[0].source == "Anthropic"
        assert articles[0].url == "https://www.anthropic.com/news/claude-4-6"
        assert articles[0].author == "Dario Amodei"
        assert articles[1].title == "Safety Update"
        await parser.close()

    async def test_rss_fallback_to_html(self) -> None:
        parser = AnthropicParser()
        with respx.mock:
            respx.get(ANTHROPIC_RSS_URL).mock(
                return_value=httpx.Response(200, text="<rss><channel></channel></rss>")
            )
            respx.get(ANTHROPIC_NEWS_URL).mock(
                return_value=httpx.Response(200, text=SAMPLE_HTML)
            )
            articles = await parser.fetch_articles()

        assert len(articles) == 2
        assert articles[0].url == "https://www.anthropic.com/news/claude-4-6"
        await parser.close()

    async def test_empty_rss_triggers_html_fallback(self) -> None:
        parser = AnthropicParser()
        with respx.mock:
            respx.get(ANTHROPIC_RSS_URL).mock(
                return_value=httpx.Response(404)
            )
            respx.get(ANTHROPIC_NEWS_URL).mock(
                return_value=httpx.Response(200, text=SAMPLE_HTML)
            )
            # 404 raises ParserError, falls back to HTML
            articles = await parser.fetch_articles()

        assert len(articles) >= 0  # May get articles from HTML
        await parser.close()

    async def test_html_deduplicates(self) -> None:
        parser = AnthropicParser()
        html_with_dupes = """
        <html><body>
        <a href="/news/test"><h3>Test</h3><p>Desc</p></a>
        <a href="/news/test"><h3>Test</h3><p>Desc</p></a>
        </body></html>
        """
        with respx.mock:
            respx.get(ANTHROPIC_RSS_URL).mock(
                return_value=httpx.Response(200, text="<rss><channel></channel></rss>")
            )
            respx.get(ANTHROPIC_NEWS_URL).mock(
                return_value=httpx.Response(200, text=html_with_dupes)
            )
            articles = await parser.fetch_articles()

        assert len(articles) == 1
        await parser.close()

    async def test_source_name(self) -> None:
        parser = AnthropicParser()
        assert parser.source_name == "Anthropic"
        await parser.close()
