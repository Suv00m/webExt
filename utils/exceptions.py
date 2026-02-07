"""
Custom exceptions for the web crawling service.

This module defines a hierarchy of exceptions for handling various
error conditions during web crawling.
"""


class WebExtError(Exception):
    """Base exception for web crawling errors."""

    def __init__(self, message: str, details: dict | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}

    def to_dict(self) -> dict:
        """Convert exception to dictionary for JSON serialization."""
        return {
            "error_type": self.__class__.__name__,
            "message": self.message,
            "details": self.details,
        }


class ValidationError(WebExtError):
    """Raised when input validation fails."""

    pass


class CrawlError(WebExtError):
    """Raised when web crawling fails."""

    pass


class NetworkError(WebExtError):
    """Raised when network request fails."""

    pass


class ContentExtractionError(WebExtError):
    """Raised when content extraction from page fails."""

    pass


class TimeoutError(WebExtError):
    """Raised when crawl operation times out."""

    pass
