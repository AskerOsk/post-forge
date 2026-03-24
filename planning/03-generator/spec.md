# 03-generator — Content Generation & AI Curation

## Overview

Build the content generation layer that uses Claude API to create original, platform-adapted posts from parsed articles. Includes AI curation logic that evaluates which articles are worth publishing (not every article gets posted). Generates Telegram posts (500-800 chars) and LinkedIn posts (1200-1500 chars) with proper attribution.

## Reference

- Full project requirements: `planning/requirements.md`
- Project architecture: `CLAUDE.md` (Architecture section)
- Interview context: `planning/deep_project_interview.md`
- Existing prompt ideas: `prompts.md` (in project root)

## What This Split Produces

### Prompt Templates (`src/generator/prompts.py`)
System prompts for each platform and the curation step:
- **Curation prompt:** Evaluate an article's relevance/importance — should it be published?
- **Telegram prompt:** Generate concise 500-800 character post with attribution
- **LinkedIn prompt:** Generate professional 1200-1500 character post with attribution

### AI Curation Logic
- Evaluate articles for publishing worthiness using Claude
- Return a curation decision: publish (both platforms), publish (Telegram only), skip
- Consider: novelty, significance, relevance to AI practitioners

### Telegram Formatter (`src/generator/telegram.py`)
- `TelegramFormatter` class: Article -> TelegramPost
- Calls Claude Sonnet 4.6 API to generate post text
- Validates output length (500-800 chars)
- Handles Telegram-specific formatting (HTML or Markdown)

### LinkedIn Formatter (`src/generator/linkedin.py`)
- `LinkedInFormatter` class: Article -> LinkedInPost
- Calls Claude Sonnet 4.6 API to generate post text
- Validates output length (1200-1500 chars)
- Professional tone appropriate for LinkedIn

## Key Design Decisions

- **Original content only:** The generator creates original commentary/analysis — it does NOT copy article text. Always includes attribution to the source.
- **AI-curated pipeline:** The agent decides which articles are worth posting. This is a core differentiator per user interview — not every article gets a post.
- **Claude Sonnet 4.6 for generation:** Cost-effective for routine post generation. Claude Opus 4.6 available for complex tasks if needed.
- **Retry on bad output:** If generated text doesn't meet length constraints, retry with adjusted prompt (max 3 attempts).
- **Platform-specific tone:** Telegram is concise and punchy; LinkedIn is professional and analytical.

## Technical Constraints

- Uses `anthropic` Python SDK for Claude API calls
- Retry with exponential backoff for API rate limits
- Custom `GeneratorError` exceptions from 01-foundation
- Tests in `tests/test_generator/` — mock Claude API responses
- Test edge cases: too-long output, too-short output, API errors, rate limits

## Dependencies on Other Splits

- **01-foundation:** Article, TelegramPost, LinkedInPost models, config (ANTHROPIC_API_KEY), exceptions

## What Other Splits Need From This

- **05-agent-orchestration:** Calls curation logic and formatters to generate posts from articles
