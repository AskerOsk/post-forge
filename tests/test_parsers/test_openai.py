"""Tests for the OpenAI blog parser."""

import httpx
import respx

from src.parsers.openai import OPENAI_BLOG_URL, OPENAI_RSS_URL, OpenAIParser

SAMPLE_RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
<channel>
  <title>OpenAI Blog</title>
  <item>
    <title>GPT-5 Release</title>
    <link>https://openai.com/blog/gpt-5</link>
    <description>Announcing GPT-5.</description>
  </item>
</channel>
</rss>"""

SAMPLE_HTML = """
<html><body>
<a href="/blog/gpt-5">
  <h3>GPT-5 Release</h3>
  <p>Announcing GPT-5.</p>
</a>
<a href="/blog/">All posts</a>
</body></html>
"""


class TestOpenAIParser:
    async def test_rss_parsing(self) -> None:
        parser = OpenAIParser()
        with respx.mock:
            respx.get(OPENAI_RSS_URL).mock(
                return_value=httpx.Response(200, text=SAMPLE_RSS)
            )
            articles = await parser.fetch_articles()

        assert len(articles) == 1
        assert articles[0].title == "GPT-5 Release"
        assert articles[0].source == "OpenAI"
        await parser.close()

    async def test_fallback_to_html(self) -> None:
        parser = OpenAIParser()
        with respx.mock:
            respx.get(OPENAI_RSS_URL).mock(
                return_value=httpx.Response(200, text="<rss><channel></channel></rss>")
            )
            respx.get(OPENAI_BLOG_URL).mock(
                return_value=httpx.Response(200, text=SAMPLE_HTML)
            )
            articles = await parser.fetch_articles()

        assert len(articles) == 1
        assert articles[0].url == "https://openai.com/blog/gpt-5"
        await parser.close()

    async def test_source_name(self) -> None:
        parser = OpenAIParser()
        assert parser.source_name == "OpenAI"
        await parser.close()
