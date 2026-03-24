"""Custom exception hierarchy for PostForge."""


class PostForgeError(Exception):
    """Base exception for all PostForge errors."""


class ConfigError(PostForgeError):
    """Configuration-related errors (missing keys, invalid values)."""


class StorageError(PostForgeError):
    """Database and storage layer errors."""


class ParserError(PostForgeError):
    """Blog parsing errors (network, HTML structure, etc.)."""


class GeneratorError(PostForgeError):
    """Content generation errors (API calls, validation)."""


class PublisherError(PostForgeError):
    """Publishing errors (MCP server, delivery)."""


class RateLimitError(PostForgeError):
    """API rate limit exceeded — caller should retry with backoff."""


class AuthenticationError(PostForgeError):
    """Invalid or expired authentication credentials."""


class TimeoutError(PostForgeError):
    """Operation timed out."""
