# Deep Project Interview — PostForge

## Q1: How do you naturally divide this project?

**Answer:** By layer — parsers as one unit, generator as another, publishers as another, storage/infra as foundation.

## Q2: What's the most uncertain or complex part?

**Answer (multiple):**
- MCP integrations — getting Telegram/LinkedIn MCP servers working correctly is the riskiest part
- Content generation — prompt engineering and getting quality posts with proper formatting is hardest

## Q3: Existing code status?

**Answer:** Some scaffolding — pyproject.toml, Dockerfile, docker-compose.yml, CI configs, README exist. No `src/` directory or application code yet.

**Observed scaffolding:**
- `pyproject.toml` with all dependencies defined (claude-agent-sdk, anthropic, httpx, beautifulsoup4, feedparser, aiosqlite, pydantic, structlog, etc.)
- `Dockerfile`, `docker-compose.yml`
- `ci.yml`, `pipeline.yml` (GitHub Actions)
- `architecture.md`, `prompts.md`, `requirements.md` (design docs)
- No `src/` directory exists

## Q4: Agent orchestration — deterministic or AI-curated?

**Answer:** AI-curated — the agent evaluates articles and decides which ones are worth posting based on relevance/importance. This adds a curation/filtering step to the pipeline.

## Q5: MCP server readiness?

**Answer:** Not tested yet — haven't set up or tested any MCP servers. Integration will be from scratch.

## Key Insights

1. **Layer-first approach** aligns with the architecture in CLAUDE.md: parsers → generator → publishers with shared models/storage
2. **Foundation layer is critical** — models, config, storage, and exceptions need to exist before anything else
3. **MCP risk is high** — both Telegram and LinkedIn MCP servers are untested, making publisher layer the riskiest
4. **AI curation adds complexity** — the agent isn't just a pipeline runner, it makes editorial decisions about which articles to publish
5. **Content generation needs iteration** — prompt engineering for two different platforms (500-800 char Telegram, 1200-1500 char LinkedIn) with proper attribution
