"""Unit tests for HTML cleaner module."""

import pytest
import sys
import os

# Add project root to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from wx_mcp_analyzer.cleaner.html_cleaner import WeChatHTMLCleaner, clean_wechat_html


class TestWeChatHTMLCleaner:
    """Test cases for WeChatHTMLCleaner class."""
    
    @pytest.fixture
    def sample_html(self):
        """Sample WeChat-style HTML for testing."""
        return '''
<!DOCTYPE html>
<html>
<head>
    <title>Test Article</title>
    <style>
        .content { color: red; }
    </style>
    <link rel="stylesheet" href="styles.css">
    <script>
        console.log("This should be removed");
    </script>
</head>
<body>
    <div id="js_content">
        <h1 style="color: blue;" onclick="alert('click')">Test Article Title</h1>
        <p style="margin: 10px;" onload="doSomething()">
            This is a paragraph with some content that should be preserved.
            It has enough text to pass the minimum length requirement.
            This paragraph contains important information that needs to be kept.
        </p>
        <img data-src="https://example.com/image.jpg" alt="Test Image" />
        <div class="content" style="background: yellow;">
            <p>Another paragraph with more content to ensure we meet the minimum length.</p>
            <script>alert("This script should be removed too");</script>
        </div>
    </div>
    <script>
        // This script should also be removed
        function unwantedFunction() {
            return "remove me";
        }
    </script>
</body>
</html>
'''
    
    @pytest.fixture
    def cleaner(self):
        """Create a cleaner instance with default settings."""
        return WeChatHTMLCleaner(min_content_length=200)
    
    def test_clean_html_success(self, cleaner, sample_html):
        """Test successful HTML cleaning."""
        cleaned = cleaner.clean_html(sample_html)
        
        assert cleaned is not None
        assert len(cleaned) > 0
        
        # Check that unwanted elements are removed
        assert "<script>" not in cleaned
        assert "<style>" not in cleaned
        assert 'rel="stylesheet"' not in cleaned
        assert 'style=' not in cleaned
        assert 'onclick=' not in cleaned
        assert 'onload=' not in cleaned
        
        # Check that content is preserved
        assert "Test Article Title" in cleaned
        assert "important information" in cleaned
        
        # Check that images are normalized
        assert 'src="https://example.com/image.jpg"' in cleaned
        assert 'data-src=' not in cleaned
    
    def test_clean_html_empty_input(self, cleaner):
        """Test cleaning with empty input."""
        assert cleaner.clean_html("") is None
        assert cleaner.clean_html(None) is None
        assert cleaner.clean_html("   ") is None
    
    def test_clean_html_content_too_short(self, cleaner):
        """Test cleaning when content is too short after cleaning."""
        short_html = '<div id="js_content"><p>Short</p></div>'
        assert cleaner.clean_html(short_html) is None
    
    def test_content_selectors_priority(self, cleaner):
        """Test that content selectors are tried in priority order."""
        # Test #js_content selector (highest priority)
        html_with_js_content = '''
        <body>
            <div>Outside content</div>
            <div id="js_content">
                <p>Main content that should be selected with enough text to pass minimum length requirements. 
                   This paragraph has sufficient content to ensure it meets the 200 character minimum length
                   requirement for the cleaner to consider it valid content worth processing and returning.</p>
            </div>
        </body>
        '''
        cleaned = cleaner.clean_html(html_with_js_content)
        assert cleaned is not None
        assert "Main content" in cleaned
        assert "Outside content" not in cleaned
    
    def test_fallback_to_body(self, cleaner):
        """Test fallback to body when no content selectors match."""
        html_without_selectors = '''
        <body>
            <p>This content should be selected when no specific selectors match. 
               It has enough text to pass the minimum length requirement for testing purposes.
               This ensures the fallback mechanism works correctly.</p>
        </body>
        '''
        cleaned = cleaner.clean_html(html_without_selectors)
        assert cleaned is not None
        assert "This content should be selected" in cleaned
    
    def test_image_normalization(self, cleaner):
        """Test img[data-src] normalization."""
        html_with_images = '''
        <div id="js_content">
            <p>Article with images and enough content to pass minimum length requirements for testing purposes.
               This paragraph needs to be sufficiently long to meet the 200 character minimum threshold that
               the HTML cleaner uses to determine if content is worth keeping and processing.</p>
            <img data-src="https://example.com/image1.jpg" alt="Image 1" />
            <img src="https://example.com/image2.jpg" data-src="https://example.com/lazy.jpg" alt="Image 2" />
            <img alt="Image 3" />
        </div>
        '''
        cleaned = cleaner.clean_html(html_with_images)
        assert cleaned is not None
        assert 'src="https://example.com/image1.jpg"' in cleaned
        assert 'src="https://example.com/lazy.jpg"' in cleaned  # data-src overwrites src
        assert 'data-src=' not in cleaned
    
    def test_event_attributes_removal(self, cleaner):
        """Test removal of various event attributes."""
        html_with_events = '''
        <div id="js_content">
            <p onclick="click()" onload="load()" onmouseover="hover()">
                Content with event handlers that should be removed. This paragraph has enough text to pass 
                the minimum length requirement of 200 characters for the HTML cleaner to consider it valid
                content worth processing and returning to the caller.
            </p>
            <button ondblclick="doubleClick()" onkeydown="keyDown()">Button</button>
        </div>
        '''
        cleaned = cleaner.clean_html(html_with_events)
        assert cleaned is not None
        assert 'onclick=' not in cleaned
        assert 'onload=' not in cleaned
        assert 'onmouseover=' not in cleaned
        assert 'ondblclick=' not in cleaned
        assert 'onkeydown=' not in cleaned
    
    def test_convenience_function(self, sample_html):
        """Test the convenience function clean_wechat_html."""
        cleaned = clean_wechat_html(sample_html)
        assert cleaned is not None
        assert "Test Article Title" in cleaned
        assert "<script>" not in cleaned
        
        # Test with custom min_content_length
        cleaned_short = clean_wechat_html("<div id='js_content'><p>Short</p></div>", min_content_length=50)
        assert cleaned_short is None