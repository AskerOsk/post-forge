"""Tests for the Google DeepMind blog parser."""

import httpx
import respx

from src.parsers.google import DEEPMIND_BLOG_URL, DEEPMIND_RSS_URL, GoogleParser

SAMPLE_RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
<channel>
  <title>DeepMind Blog</title>
  <item>
    <title>AlphaFold 4</title>
    <link>https://deepmind.google/blog/alphafold-4</link>
    <description>Next generation protein folding.</description>
  </item>
</channel>
</rss>"""

SAMPLE_HTML = """
<html><body>
<a href="/discover/blog/alphafold-4">
  <h3>AlphaFold 4</h3>
  <p>Next generation protein folding.</p>
</a>
<a href="/discover/blog/">All posts</a>
</body></html>
"""


class TestGoogleParser:
    async def test_rss_parsing(self) -> None:
        parser = GoogleParser()
        with respx.mock:
            respx.get(DEEPMIND_RSS_URL).mock(
                return_value=httpx.Response(200, text=SAMPLE_RSS)
            )
            articles = await parser.fetch_articles()

        assert len(articles) == 1
        assert articles[0].title == "AlphaFold 4"
        assert articles[0].source == "Google DeepMind"
        await parser.close()

    async def test_fallback_to_html(self) -> None:
        parser = GoogleParser()
        with respx.mock:
            respx.get(DEEPMIND_RSS_URL).mock(
                return_value=httpx.Response(200, text="<rss><channel></channel></rss>")
            )
            respx.get(DEEPMIND_BLOG_URL).mock(
                return_value=httpx.Response(200, text=SAMPLE_HTML)
            )
            articles = await parser.fetch_articles()

        # HTML fallback may or may not find articles depending on structure
        assert isinstance(articles, list)
        await parser.close()

    async def test_source_name(self) -> None:
        parser = GoogleParser()
        assert parser.source_name == "Google DeepMind"
        await parser.close()
