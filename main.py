"""
RunPod serverless handler for web crawling.

This module provides the main entry point for the RunPod serverless
web crawling service using Crawl4AI.

Version: 1.0.0
"""

from typing import Any, Dict

import runpod
from loguru import logger
from pydantic import ValidationError as PydanticValidationError

from models.schemas import (
    CrawlRequest,
    CrawlResponse,
    ErrorResponse,
)
from utils.crawler import get_crawler
from utils.exceptions import (
    ContentExtractionError,
    CrawlError,
    NetworkError,
    TimeoutError,
    ValidationError,
    WebExtError,
)


def handler(job: Dict[str, Any]) -> Dict[str, Any]:
    """
    RunPod serverless handler for web crawling.

    Accepts a job containing a URL and crawl options,
    processes the page using Crawl4AI, and returns extracted content.

    Args:
        job: RunPod job dictionary containing 'input' with crawl parameters.

    Returns:
        Dictionary with crawl results or error information.
    """
    job_input = job.get("input", {})
    source_url = job_input.get("url", "")

    logger.info(f"Processing crawl job for: {source_url}")

    try:
        # Validate and parse request
        try:
            request = CrawlRequest(**job_input)
        except PydanticValidationError as e:
            logger.warning(f"Input validation failed: {e}")
            return ErrorResponse(
                error_type="ValidationError",
                message="Invalid input parameters",
                details={"errors": e.errors()},
                source_url=source_url or None,
            ).model_dump()

        # Get crawler instance
        crawler = get_crawler()

        # Crawl the page
        content, metadata, links, images = crawler.crawl(request)

        # Build success response
        response = CrawlResponse(
            content=content,
            metadata=metadata,
            source_url=request.url,
            links=links if request.include_links else None,
            images=images if request.include_images else None,
        )

        logger.info(f"Crawl successful: {metadata.content_length} characters extracted")
        return response.model_dump()

    except ValidationError as e:
        logger.warning(f"Validation error: {e.message}")
        return ErrorResponse(
            error_type="ValidationError",
            message=e.message,
            details=e.details,
            source_url=source_url or None,
        ).model_dump()

    except NetworkError as e:
        logger.error(f"Network error: {e.message}")
        return ErrorResponse(
            error_type="NetworkError",
            message=e.message,
            details=e.details,
            source_url=source_url or None,
        ).model_dump()

    except TimeoutError as e:
        logger.error(f"Timeout error: {e.message}")
        return ErrorResponse(
            error_type="TimeoutError",
            message=e.message,
            details=e.details,
            source_url=source_url or None,
        ).model_dump()

    except ContentExtractionError as e:
        logger.error(f"Content extraction error: {e.message}")
        return ErrorResponse(
            error_type="ContentExtractionError",
            message=e.message,
            details=e.details,
            source_url=source_url or None,
        ).model_dump()

    except CrawlError as e:
        logger.error(f"Crawl error: {e.message}")
        return ErrorResponse(
            error_type="CrawlError",
            message=e.message,
            details=e.details,
            source_url=source_url or None,
        ).model_dump()

    except WebExtError as e:
        logger.error(f"Web extraction error: {e.message}")
        return ErrorResponse(
            error_type=e.__class__.__name__,
            message=e.message,
            details=e.details,
            source_url=source_url or None,
        ).model_dump()

    except Exception as e:
        logger.exception(f"Unexpected error during crawl: {e}")
        return ErrorResponse(
            error_type="InternalError",
            message="An unexpected error occurred during web crawling",
            details={"error": str(e)},
            source_url=source_url or None,
        ).model_dump()


# Start RunPod serverless handler
if __name__ == "__main__":
    import asyncio
    import logging

    # Suppress asyncio's "Task exception was never retrieved" warning for SystemExit
    logging.getLogger("asyncio").setLevel(logging.CRITICAL)

    try:
        runpod.serverless.start({"handler": handler})
    except SystemExit:
        pass
