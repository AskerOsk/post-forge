FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    nodejs \
    npm \
    && rm -rf /var/lib/apt/lists/*

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Install MCP servers globally
RUN npm install -g @iqai/mcp-telegram @anthropic/mcp-fetch

# Copy dependency files first (cache layer)
COPY pyproject.toml uv.lock* ./

# Install Python dependencies
RUN uv sync --no-dev --no-editable

# Copy application code
COPY src/ src/
COPY CLAUDE.md .

# Create data directory for SQLite
RUN mkdir -p /app/data

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

ENTRYPOINT ["uv", "run", "python", "-m", "src.main"]
