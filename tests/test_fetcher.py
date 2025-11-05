"""Smoke tests for fetcher module."""

import pytest
import sys
import os

# Add project root to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from wx_mcp_analyzer.fetcher.playwright_fetcher import WeChatFetcher, fetch_wechat_article_sync


class TestWeChatFetcher:
    """Smoke tests for WeChatFetcher (marked as slow)."""
    
    @pytest.mark.slow
    @pytest.mark.asyncio
    async def test_fetcher_context_manager(self):
        """Test that fetcher can be used as async context manager."""
        async with WeChatFetcher() as fetcher:
            assert fetcher.browser is not None
            # Don't actually fetch a page in this basic test
    
    @pytest.mark.slow
    def test_sync_fetch_invalid_url(self):
        """Test sync fetch with invalid URL (should raise exception)."""
        with pytest.raises(Exception):
            fetch_wechat_article_sync("https://invalid-domain.com", timeout_sec=5)
    
    @pytest.mark.slow
    def test_sync_fetch_short_timeout(self):
        """Test sync fetch with very short timeout (should timeout)."""
        # Use a real WeChat domain but with impossible timeout
        with pytest.raises(Exception) as exc_info:
            fetch_wechat_article_sync("https://mp.weixin.qq.com", timeout_sec=0.1)
        
        # Should be some kind of timeout or navigation error
        error_msg = str(exc_info.value).lower()
        assert any(keyword in error_msg for keyword in ["timeout", "navigation", "error"])


class TestFetcherIntegration:
    """Integration tests that actually fetch content (very slow)."""
    
    @pytest.mark.slow
    @pytest.mark.integration
    def test_fetch_real_wechat_article(self):
        """Test fetching a real WeChat article (if available).
        
        Note: This test may fail if:
        - No internet connection
        - WeChat blocks the request
        - Article is no longer available
        - Playwright browser not properly installed
        
        It's marked as integration test and can be skipped in CI.
        """
        pytest.skip("Skipping real article fetch - would need actual WeChat article URL")
        
        # Example implementation (commented out):
        # try:
        #     html = fetch_wechat_article_sync(
        #         "https://mp.weixin.qq.com/s/some-real-article-id", 
        #         timeout_sec=30
        #     )
        #     assert html is not None
        #     assert len(html) > 1000  # Should be substantial content
        #     assert "html" in html.lower()
        # except Exception as e:
        #     pytest.skip(f"Cannot fetch real article: {e}")


@pytest.mark.slow
def test_fetcher_module_imports():
    """Test that fetcher module imports work correctly."""
    from wx_mcp_analyzer.fetcher.playwright_fetcher import WeChatFetcher, fetch_wechat_article_sync
    
    # Basic smoke test - just ensure classes/functions exist
    assert WeChatFetcher is not None
    assert fetch_wechat_article_sync is not None
    assert callable(fetch_wechat_article_sync)