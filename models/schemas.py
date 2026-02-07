"""
Pydantic models for web crawling request/response schemas.
"""

from typing import Literal, Optional

from pydantic import BaseModel, Field, HttpUrl

# Type aliases for output formats
OutputFormat = Literal["markdown", "html", "text", "cleaned_html"]


class CrawlRequest(BaseModel):
    """Request model for web crawling."""

    url: str = Field(
        ...,
        description="URL of the webpage to crawl",
    )
    output_format: OutputFormat = Field(
        default="markdown",
        description="Output format for extracted content.",
    )
    include_links: bool = Field(
        default=True,
        description="Include hyperlinks in the output.",
    )
    include_images: bool = Field(
        default=False,
        description="Include image URLs/descriptions in the output.",
    )
    word_count_threshold: int = Field(
        default=10,
        ge=0,
        description="Minimum word count for content blocks to be included.",
    )
    exclude_external_links: bool = Field(
        default=False,
        description="Exclude links to external domains.",
    )
    timeout: int = Field(
        default=30,
        ge=5,
        le=120,
        description="Request timeout in seconds.",
    )
    wait_for_selector: Optional[str] = Field(
        default=None,
        description="CSS selector to wait for before extracting content (for JS-rendered pages).",
    )
    remove_selectors: Optional[list[str]] = Field(
        default=None,
        description="CSS selectors for elements to remove before extraction.",
    )
    only_main_content: bool = Field(
        default=True,
        description="Extract only the main content, excluding navigation, footers, etc.",
    )


class CrawlMetadata(BaseModel):
    """Metadata about the crawl process."""

    title: Optional[str] = Field(
        default=None,
        description="Page title.",
    )
    description: Optional[str] = Field(
        default=None,
        description="Page meta description.",
    )
    processing_time_ms: float = Field(
        ...,
        description="Processing time in milliseconds.",
    )
    output_format: str = Field(
        ...,
        description="The output format used.",
    )
    content_length: int = Field(
        ...,
        description="Length of extracted content in characters.",
    )
    links_count: int = Field(
        default=0,
        description="Number of links extracted.",
    )
    images_count: int = Field(
        default=0,
        description="Number of images found.",
    )


class CrawlResponse(BaseModel):
    """Response model for successful web crawl."""

    status: Literal["success"] = "success"
    content: str = Field(
        ...,
        description="LLM-ready extracted text content.",
    )
    metadata: CrawlMetadata = Field(
        ...,
        description="Metadata about the crawl process.",
    )
    source_url: str = Field(
        ...,
        description="The original URL that was crawled.",
    )
    links: Optional[list[dict]] = Field(
        default=None,
        description="Extracted links with text and href.",
    )
    images: Optional[list[dict]] = Field(
        default=None,
        description="Extracted images with src and alt text.",
    )


class ErrorResponse(BaseModel):
    """Response model for crawl errors."""

    status: Literal["error"] = "error"
    error_type: str = Field(
        ...,
        description="Type of error that occurred.",
    )
    message: str = Field(
        ...,
        description="Human-readable error message.",
    )
    details: Optional[dict] = Field(
        default=None,
        description="Additional error details.",
    )
    source_url: Optional[str] = Field(
        default=None,
        description="The URL that was being crawled when error occurred.",
    )
