"""WeChat MCP Analyzer server."""

import sys
import platform
from urllib.parse import urlparse
from fastmcp import FastMCP

# Import from the same package
from ..fetcher.playwright_fetcher import fetch_wechat_article_sync
from ..cleaner.html_cleaner import clean_wechat_html

# Initialize the FastMCP server
mcp = FastMCP("wx-mcp-analyzer")

@mcp.tool()
def health_check() -> dict:
    """
    Check the health status of the MCP server and environment.
    
    Returns:
        dict: Status information including Python version and platform details
    """
    return {
        "status": "ok",
        "python_version": sys.version,
        "platform": platform.platform(),
        "server": "wx-mcp-analyzer"
    }

@mcp.tool()
def fetch_wechat_article(url: str, timeout_sec: int = 20, inline_images: bool = False) -> dict:
    """
    Fetch and clean a WeChat article from mp.weixin.qq.com.

    Usage guidance for AI assistants:
    - If you receive an error with code `fetch_timeout`, immediately retry this tool call with a larger
      `timeout_sec` value (e.g., 20 → 30 → 45; typical articles load in 2-10 seconds depending on environment).
    - Keep `inline_images=false` for initial attempts; enable it only if the user asks for inlined images.

    Args:
        url: WeChat article URL (must be mp.weixin.qq.com domain)
        timeout_sec: Timeout in seconds for page loading (default: 20)
        inline_images: Whether to inline images as data URLs (default: false)

    Returns:
        dict: On success, contains 'content_html' (cleaned HTML in later stages). On error, returns a
        structured object with 'error', 'message', and optional 'retry_hint'.

    Raises:
        ValueError: For invalid domain or malformed URL
    """
    # Basic URL validation
    try:
        parsed = urlparse(url)
        if parsed.hostname != "mp.weixin.qq.com":
            return {"error": "invalid_domain", "message": f"Only mp.weixin.qq.com is supported, got: {parsed.hostname}"}
    except Exception:
        return {"error": "invalid_url", "message": "Malformed URL provided"}
    
    # TODO: Implement fetcher and cleaner integration
    # For now, return a placeholder
    try:
        # Use Playwright fetcher to get raw HTML content
        raw_html = fetch_wechat_article_sync(url, timeout_sec)
        
        # Clean the HTML using the cleaner
        cleaned_html = clean_wechat_html(raw_html, min_content_length=200)
        
        if cleaned_html is None:
            return {
                "error": "empty_content",
                "message": "Article content is too short or empty after cleaning"
            }
        
        return {
            "content_html": cleaned_html
        }
        
    except Exception as e:
        # Map specific errors to our error codes
        error_msg = str(e).lower()
        if "timeout" in error_msg or "navigation" in error_msg:
            # Suggest conservative backoff: +10s for first retry, then +15s
            suggested = timeout_sec + (10 if timeout_sec <= 15 else 15)
            return {
                "error": "fetch_timeout",
                "message": f"Page loading timed out after {timeout_sec}s",
                "retry_hint": {"timeout_sec": suggested}
            }
        elif "browser" in error_msg or "playwright" in error_msg:
            return {
                "error": "render_failed",
                "message": f"Browser rendering failed: {str(e)}",
                "retry_hint": {"timeout_sec": timeout_sec + 10}
            }
        else:
            return {"error": "fetch_failed", "message": f"Unknown fetch error: {str(e)}"}


def main():
    """Entry point for the wx-mcp-analyzer command."""
    mcp.run()


if __name__ == "__main__":
    main()
