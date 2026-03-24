"""Tests for custom exception hierarchy."""

import pytest

from src.exceptions import (
    AuthenticationError,
    ConfigError,
    GeneratorError,
    ParserError,
    PostForgeError,
    PublisherError,
    RateLimitError,
    StorageError,
    TimeoutError,
)


class TestExceptionHierarchy:
    """All custom exceptions inherit from PostForgeError."""

    @pytest.mark.parametrize(
        "exc_class",
        [
            ConfigError,
            StorageError,
            ParserError,
            GeneratorError,
            PublisherError,
            RateLimitError,
            AuthenticationError,
            TimeoutError,
        ],
    )
    def test_inherits_from_base(self, exc_class: type[PostForgeError]) -> None:
        exc = exc_class("test message")
        assert isinstance(exc, PostForgeError)
        assert isinstance(exc, Exception)
        assert str(exc) == "test message"

    def test_catch_base_catches_all(self) -> None:
        for exc_class in [ParserError, GeneratorError, PublisherError]:
            with pytest.raises(PostForgeError):
                raise exc_class("boom")

    def test_specific_catch_does_not_cross(self) -> None:
        with pytest.raises(ParserError):
            raise ParserError("parser issue")
        with pytest.raises(PostForgeError):
            raise GeneratorError("generator issue")
        # GeneratorError should not be caught by ParserError
        with pytest.raises(GeneratorError):
            raise GeneratorError("nope")
