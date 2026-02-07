"""
Crawl4AI wrapper for web content extraction.

This module provides a high-level interface for crawling web pages
using the Crawl4AI library, optimized for LLM consumption.
"""

import asyncio
import time
from typing import Optional, Tuple
from urllib.parse import urlparse

import nest_asyncio

# Allow nested event loops (needed for RunPod serverless)
nest_asyncio.apply()

from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode
from crawl4ai.content_filter_strategy import PruningContentFilter
from crawl4ai.markdown_generation_strategy import DefaultMarkdownGenerator
from loguru import logger

from models.schemas import (
    CrawlMetadata,
    CrawlRequest,
    OutputFormat,
)
from utils.exceptions import (
    ContentExtractionError,
    CrawlError,
    NetworkError,
    TimeoutError,
)

# Global crawler instance for serverless reuse
_crawler_instance: Optional["WebCrawler"] = None


def get_crawler() -> "WebCrawler":
    """
    Get or create a WebCrawler instance.

    Uses a cached global instance for serverless performance optimization.

    Returns:
        WebCrawler instance.
    """
    global _crawler_instance

    if _crawler_instance is None:
        _crawler_instance = WebCrawler()
    return _crawler_instance


class WebCrawler:
    """
    High-level wrapper for Crawl4AI web content extraction.

    Provides a simplified interface for crawling web pages with
    configurable options optimized for LLM consumption.
    """

    def __init__(self):
        """Initialize the WebCrawler."""
        self._browser_config = BrowserConfig(
            headless=True,
            verbose=False,
        )

    async def _crawl_async(
        self,
        request: CrawlRequest,
    ) -> Tuple[str, CrawlMetadata, Optional[list], Optional[list]]:
        """
        Async implementation of web crawling.

        Args:
            request: Crawl request with URL and options.

        Returns:
            Tuple of (content, metadata, links, images).
        """
        start_time = time.time()

        # Configure content filter for main content extraction
        content_filter = None
        if request.only_main_content:
            content_filter = PruningContentFilter(
                threshold=0.48,
                threshold_type="fixed",
                min_word_threshold=request.word_count_threshold,
            )

        # Configure markdown generator
        md_generator = DefaultMarkdownGenerator(
            content_filter=content_filter,
            options={
                "include_links_on_markdown": request.include_links,
                "include_images_markdown": request.include_images,
            },
        )

        # Build crawler run config
        run_config = CrawlerRunConfig(
            cache_mode=CacheMode.BYPASS,
            markdown_generator=md_generator,
            wait_for=request.wait_for_selector,
            excluded_selector=",".join(request.remove_selectors) if request.remove_selectors else None,
            page_timeout=request.timeout * 1000,
        )

        logger.info(f"Crawling URL: {request.url}")

        try:
            async with AsyncWebCrawler(config=self._browser_config) as crawler:
                result = await crawler.arun(
                    url=request.url,
                    config=run_config,
                )

                if not result.success:
                    raise CrawlError(
                        f"Crawl failed: {result.error_message or 'Unknown error'}",
                        details={"url": request.url},
                    )

                # Extract content based on output format
                content = self._extract_content(result, request.output_format)

                if not content or len(content.strip()) == 0:
                    raise ContentExtractionError(
                        "No content could be extracted from the page",
                        details={"url": request.url},
                    )

                # Calculate processing time
                processing_time_ms = (time.time() - start_time) * 1000

                # Extract links if available
                links = None
                links_count = 0
                if request.include_links and result.links:
                    links = [
                        {"href": link.get("href", ""), "text": link.get("text", "")}
                        for link in result.links.get("internal", []) + result.links.get("external", [])
                        if link.get("href")
                    ]
                    if request.exclude_external_links:
                        base_domain = urlparse(request.url).netloc
                        links = [
                            link for link in links
                            if urlparse(link["href"]).netloc == base_domain or not urlparse(link["href"]).netloc
                        ]
                    links_count = len(links)

                # Extract images if available
                images = None
                images_count = 0
                if request.include_images and result.media:
                    images = [
                        {"src": img.get("src", ""), "alt": img.get("alt", "")}
                        for img in result.media.get("images", [])
                        if img.get("src")
                    ]
                    images_count = len(images)

                # Build metadata
                metadata = CrawlMetadata(
                    title=result.metadata.get("title") if result.metadata else None,
                    description=result.metadata.get("description") if result.metadata else None,
                    processing_time_ms=processing_time_ms,
                    output_format=request.output_format,
                    content_length=len(content),
                    links_count=links_count,
                    images_count=images_count,
                )

                logger.info(
                    f"Crawl complete: {metadata.content_length} chars in {metadata.processing_time_ms:.2f}ms"
                )

                return content, metadata, links, images

        except asyncio.TimeoutError as e:
            raise TimeoutError(
                f"Crawl timed out after {request.timeout} seconds",
                details={"url": request.url, "timeout": request.timeout},
            ) from e
        except CrawlError:
            raise
        except ContentExtractionError:
            raise
        except Exception as e:
            error_msg = str(e).lower()
            if "timeout" in error_msg:
                raise TimeoutError(
                    f"Crawl timed out: {e}",
                    details={"url": request.url},
                ) from e
            elif any(x in error_msg for x in ["connection", "network", "dns", "refused"]):
                raise NetworkError(
                    f"Network error while crawling: {e}",
                    details={"url": request.url},
                ) from e
            else:
                raise CrawlError(
                    f"Failed to crawl page: {e}",
                    details={"url": request.url},
                ) from e

    def _extract_content(self, result, output_format: OutputFormat) -> str:
        """
        Extract content from crawl result based on format.

        Args:
            result: Crawl4AI result object.
            output_format: Desired output format.

        Returns:
            Extracted content as string.
        """
        if output_format == "markdown":
            return result.markdown or result.markdown_v2.raw_markdown or ""
        elif output_format == "html":
            return result.html or ""
        elif output_format == "text":
            return result.text or ""
        elif output_format == "cleaned_html":
            return result.cleaned_html or ""
        else:
            # Default to markdown
            return result.markdown or ""

    def crawl(
        self,
        request: CrawlRequest,
    ) -> Tuple[str, CrawlMetadata, Optional[list], Optional[list]]:
        """
        Crawl a web page and extract content.

        Args:
            request: Crawl request with URL and options.

        Returns:
            Tuple of (content, metadata, links, images).

        Raises:
            CrawlError: If crawling fails.
            NetworkError: If network request fails.
            ContentExtractionError: If content extraction fails.
            TimeoutError: If operation times out.
        """
        return asyncio.run(self._crawl_async(request))
