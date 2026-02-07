# WebExt - Web Crawling Service

RunPod serverless web crawling service using [Crawl4AI](https://github.com/unclecode/crawl4ai) for LLM-optimized content extraction.

## Features

- Crawl any public webpage and extract clean, LLM-ready content
- Multiple output formats: Markdown, HTML, text, cleaned HTML
- JavaScript-rendered page support via Playwright
- Configurable content filtering (main content only, word thresholds)
- Link and image extraction
- Custom CSS selector support for waiting and element removal

## API

### Request Schema

```json
{
    "input": {
        "url": "https://example.com",
        "output_format": "markdown",
        "include_links": true,
        "include_images": false,
        "word_count_threshold": 10,
        "exclude_external_links": false,
        "timeout": 30,
        "wait_for_selector": null,
        "remove_selectors": null,
        "only_main_content": true
    }
}
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `url` | string | required | URL of the webpage to crawl |
| `output_format` | string | `"markdown"` | Output format: `markdown`, `html`, `text`, `cleaned_html` |
| `include_links` | boolean | `true` | Include hyperlinks in output |
| `include_images` | boolean | `false` | Include image URLs/descriptions |
| `word_count_threshold` | integer | `10` | Minimum words per content block |
| `exclude_external_links` | boolean | `false` | Exclude links to external domains |
| `timeout` | integer | `30` | Request timeout in seconds (5-120) |
| `wait_for_selector` | string | `null` | CSS selector to wait for (JS pages) |
| `remove_selectors` | array | `null` | CSS selectors to remove before extraction |
| `only_main_content` | boolean | `true` | Extract only main content |

### Response Schema

#### Success Response

```json
{
    "status": "success",
    "content": "# Page Title\n\nExtracted markdown content...",
    "metadata": {
        "title": "Page Title",
        "description": "Meta description",
        "processing_time_ms": 1234.56,
        "output_format": "markdown",
        "content_length": 5678,
        "links_count": 42,
        "images_count": 10
    },
    "source_url": "https://example.com",
    "links": [
        {"href": "https://example.com/page", "text": "Link Text"}
    ],
    "images": [
        {"src": "https://example.com/image.png", "alt": "Alt text"}
    ]
}
```

#### Error Response

```json
{
    "status": "error",
    "error_type": "CrawlError",
    "message": "Failed to crawl page",
    "details": {"url": "https://example.com"},
    "source_url": "https://example.com"
}
```

## Error Types

| Type | Description |
|------|-------------|
| `ValidationError` | Invalid input parameters |
| `NetworkError` | Connection or DNS failure |
| `TimeoutError` | Request exceeded timeout |
| `ContentExtractionError` | No content could be extracted |
| `CrawlError` | General crawling failure |
| `InternalError` | Unexpected server error |

## Development

### Local Setup

```bash
# Create virtual environment and install dependencies
uv sync

# Install Playwright browsers
uv run playwright install chromium

# Test locally with runpod test handler
uv run python -c "
import json
from main import handler
result = handler(json.load(open('test_input.json')))
print(json.dumps(result, indent=2))
"
```

### Docker Build

```bash
docker build -t webext:latest .
```

## Deployment

Deploy to RunPod as a serverless endpoint using the built Docker image.
