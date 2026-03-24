# Claude Code Plugin Workflow

Step-by-step guide for developing this project using Claude Code plugins.

## Prerequisites

1. Install Claude Code: `curl -fsSL https://claude.ai/install.sh | bash`
2. Anthropic API key or Claude Pro/Max subscription
3. Clone this repository and `cd postforge`

## Step 1: Install plugins

```bash
# Open Claude Code in the project directory
claude

# Install The Deep Trilogy (architecture → planning → implementation)
/plugin marketplace add piercelamb/deep-project
/plugin install deep-project
/plugin enable deep-project
/plugin install deep-plan
/plugin enable deep-plan
/plugin install deep-implement
/plugin enable deep-implement

# Install code review
/plugin install code-review

# Install Context7 for up-to-date library docs
# (ensures Claude uses latest API versions, not stale training data)
claude mcp add -s user --transport http context7 https://mcp.context7.com/mcp

# Verify all plugins are loaded
/plugins
```

## Step 2: Decompose project (`/deep-project`)

This takes the requirements and breaks them into plannable components.

```bash
/deep-project @planning/requirements.md
```

Expected output: creates `planning/` subdirectories for each component:
```
planning/
├── requirements.md           (already exists)
├── 01-parsers/
│   └── spec.md
├── 02-storage/
│   └── spec.md
├── 03-generator/
│   └── spec.md
├── 04-publishers/
│   └── spec.md
├── 05-agent-orchestration/
│   └── spec.md
└── 06-ci-cd/
    └── spec.md
```

## Step 3: Plan each component (`/deep-plan`)

Work through components in dependency order:

```bash
# 1. Storage first (other components depend on it)
/deep-plan @planning/02-storage/spec.md

# 2. Parsers (independent, needed by agent)
/deep-plan @planning/01-parsers/spec.md

# 3. Generator (needs Article model from storage)
/deep-plan @planning/03-generator/spec.md

# 4. Publishers (needs GeneratedPost model)
/deep-plan @planning/04-publishers/spec.md

# 5. Agent orchestration (ties everything together)
/deep-plan @planning/05-agent-orchestration/spec.md

# 6. CI/CD (runs after code is written)
/deep-plan @planning/06-ci-cd/spec.md
```

Each `/deep-plan` run will:
- Research current API docs (via Context7 MCP)
- Ask clarifying questions if needed
- Produce a detailed section-by-section implementation plan
- Optionally run multi-LLM review (if GEMINI_API_KEY or OPENAI_API_KEY set)

## Step 4: Implement with TDD (`/deep-implement`)

Implement each planned component:

```bash
# Implement storage layer
/deep-implement @planning/02-storage/sections/

# Run tests to verify
# (deep-implement includes TDD — writes tests first, then code)

# Implement parsers
/deep-implement @planning/01-parsers/sections/

# Implement generator
/deep-implement @planning/03-generator/sections/

# Implement publishers
/deep-implement @planning/04-publishers/sections/

# Implement agent
/deep-implement @planning/05-agent-orchestration/sections/
```

After each implementation:
```bash
# Run tests
uv run pytest

# Run linter
uv run ruff check src/ tests/

# Type check
uv run pyright src/
```

## Step 5: Code review (`/code-review`)

Before merging, run automated review:

```bash
# Create a branch and commit your changes
git checkout -b feat/initial-implementation
git add .
git commit -m "feat: initial pipeline implementation"
git push origin feat/initial-implementation

# Create a PR on GitHub, then run review
/code-review              # Local review (output to terminal)
/code-review --comment    # Post review as PR comment
```

The review spawns 5 parallel agents checking:
- CLAUDE.md compliance
- Bug detection
- Git history context
- Code comment quality
- General code quality

Fix any issues with confidence > 80, then merge.

## Step 6: Iterate

For new features or improvements:

```bash
# Feature development with architecture review
/feature-dev "Add Twitter/X publisher"

# Quick planning for smaller changes
/deep-plan @planning/07-twitter-publisher/spec.md

# Implement
/deep-implement @planning/07-twitter-publisher/sections/

# Review
/code-review
```

## Tips

- **Start `/deep-plan` sessions fresh**: use `/clear` to avoid context drift
- **Set external LLM keys** for better plan review:
  ```bash
  export GEMINI_API_KEY=your-key    # For multi-LLM review in /deep-plan
  export OPENAI_API_KEY=your-key    # Alternative reviewer
  ```
- **Trust the confidence threshold**: `/code-review` filters at 80+ confidence by default. Issues below that threshold are usually noise.
- **Use `--dry-run`** when testing the pipeline locally to avoid accidental publishes
- **Keep CLAUDE.md updated** as the project evolves — it's the source of truth for code review compliance checks
