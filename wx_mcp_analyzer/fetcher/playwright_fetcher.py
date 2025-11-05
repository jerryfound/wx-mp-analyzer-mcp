"""
Fetcher module for retrieving WeChat article content using Playwright.
"""

import asyncio
from typing import Optional
from playwright.async_api import async_playwright, Browser, Page


class WeChatFetcher:
    """Fetches WeChat article content using headless browser."""
    
    def __init__(self):
        self.playwright = None
        self.browser: Optional[Browser] = None
    
    async def __aenter__(self):
        """Async context manager entry."""
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(headless=True)
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
    
    async def fetch_page(self, url: str, timeout_sec: int = 10) -> str:
        """
        Fetch the rendered HTML content of a WeChat article.
        
        Args:
            url: WeChat article URL
            timeout_sec: Timeout in seconds for page loading
            
        Returns:
            str: Raw HTML content after rendering
            
        Raises:
            Exception: For network errors, timeouts, or rendering failures
        """
        if not self.browser:
            raise RuntimeError("Fetcher not initialized. Use 'async with' context manager.")
        
        page: Page = await self.browser.new_page()
        
        try:
            # Navigate to the page with timeout
            # Use domcontentloaded instead of networkidle for better success rate
            await page.goto(url, wait_until="domcontentloaded", timeout=timeout_sec * 1000)
            
            # Wait for main content to be present (try common selectors)
            content_selectors = ["#js_content", ".rich_media_content", "article"]
            content_found = False
            
            for selector in content_selectors:
                try:
                    await page.wait_for_selector(selector, timeout=2000)  # 2s per selector
                    content_found = True
                    break
                except:
                    continue
            
            # If no specific content selector found, just wait a bit for JS to render
            if not content_found:
                await page.wait_for_timeout(1000)  # 1s fallback wait
            
            # Get the full page HTML
            html_content = await page.content()
            return html_content
            
        finally:
            await page.close()


def fetch_wechat_article_sync(url: str, timeout_sec: int = 10) -> str:
    """
    Synchronous wrapper for fetching WeChat article content.
    
    Args:
        url: WeChat article URL
        timeout_sec: Timeout in seconds
        
    Returns:
        str: Raw HTML content
        
    Raises:
        Exception: For fetch errors
    """
    import asyncio
    
    async def _fetch():
        async with WeChatFetcher() as fetcher:
            return await fetcher.fetch_page(url, timeout_sec)
    
    # Handle event loop conflicts
    try:
        loop = asyncio.get_running_loop()
        # If we're already in an event loop, use run_in_executor
        import concurrent.futures
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future = executor.submit(asyncio.run, _fetch())
            return future.result()
    except RuntimeError:
        # No running loop, can use asyncio.run directly
        return asyncio.run(_fetch())