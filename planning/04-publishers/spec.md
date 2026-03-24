# 04-publishers — MCP Server Integrations for Publishing

## Overview

Build the publishing layer using MCP (Model Context Protocol) servers for Telegram and LinkedIn. This is the highest-risk split — neither MCP server has been tested yet. Includes connection management, retry logic, and graceful error handling so that failure on one platform doesn't block the other.

## Reference

- Full project requirements: `planning/requirements.md`
- Project architecture: `CLAUDE.md` (Architecture + MCP Server configuration sections)
- Interview context: `planning/deep_project_interview.md`

## What This Split Produces

### Base Publisher (`src/publishers/base.py`)
Abstract base class:
- `publish(post) -> PublishResult` — main method
- Common retry logic with exponential backoff
- Connection lifecycle management

### Telegram Publisher (`src/publishers/telegram.py`)
- Publishes TelegramPost to configured channel via `@iqai/mcp-telegram` MCP server
- MCP server config: `npx -y @iqai/mcp-telegram` with `TELEGRAM_BOT_TOKEN` env
- Handles: message formatting, channel ID targeting, send confirmation
- Returns PublishResult with success/failure details

### LinkedIn Publisher (`src/publishers/linkedin.py`)
- Publishes LinkedInPost via `linkedin-mcpserver` MCP server
- Handles: post formatting, author URN, OAuth token management
- Returns PublishResult with success/failure details

### MCP Connection Management
- Start/stop MCP server subprocesses
- Configure server connections per CLAUDE.md MCP config
- Health checking and reconnection logic

## Key Design Decisions

- **MCP-based publishing:** Uses MCP servers (spawned as subprocesses via npx) rather than direct API calls. This aligns with the Claude Agent SDK architecture.
- **Independent failure:** If Telegram publish fails, LinkedIn should still proceed (and vice versa). Errors are captured in PublishResult, not thrown.
- **Retry with backoff:** All publish operations retry on transient failures (network, rate limits) with exponential backoff.
- **Dry-run support:** Publishers must support a dry-run mode that logs what would be published without actually sending.

## Risk Areas (from interview)

- **MCP servers untested:** Both `@iqai/mcp-telegram` and `linkedin-mcpserver` need to be investigated — their APIs, tool schemas, and error behavior are unknown.
- **MCP Fetch server:** `@anthropic/mcp-fetch` may also be used for full article content retrieval — needs investigation.
- **npx dependency:** MCP servers are started via `npx`, which requires Node.js. Docker setup must include Node.js.

## Technical Constraints

- Uses Claude Agent SDK's MCP client capabilities
- Custom `PublisherError` exceptions from 01-foundation
- Tests in `tests/test_publishers/` — mock MCP server interactions
- Test edge cases: server startup failure, timeout, auth errors, malformed responses

## Dependencies on Other Splits

- **01-foundation:** TelegramPost, LinkedInPost, PublishResult models, config (tokens, channel ID, person ID), exceptions

## What Other Splits Need From This

- **05-agent-orchestration:** Calls publisher.publish() to distribute generated posts
