"""HTML cleaner for WeChat articles using BeautifulSoup."""

import re
from typing import Optional, Set
from bs4 import BeautifulSoup, Tag


class WeChatHTMLCleaner:
    """Cleans HTML content from WeChat articles for downstream processing."""
    
    # Common WeChat article content selectors (in priority order)
    CONTENT_SELECTORS = [
        "#js_content",           # Most common WeChat content container
        ".rich_media_content",   # Alternative container
        "#page-content",         # Fallback
        ".article_content",      # Another fallback
    ]
    
    # Event attributes to remove (common JavaScript events)
    EVENT_ATTRIBUTES = {
        'onclick', 'onload', 'onunload', 'onchange', 'onsubmit', 'onreset',
        'onselect', 'onblur', 'onfocus', 'onkeydown', 'onkeypress', 'onkeyup',
        'onmousedown', 'onmousemove', 'onmouseout', 'onmouseover', 'onmouseup',
        'ondblclick', 'ondrag', 'ondragend', 'ondragenter', 'ondragleave',
        'ondragover', 'ondragstart', 'ondrop', 'onscroll', 'onwheel',
        'onabort', 'oncanplay', 'oncanplaythrough', 'oncuechange', 'ondurationchange',
        'onemptied', 'onended', 'onerror', 'onloadeddata', 'onloadedmetadata',
        'onloadstart', 'onpause', 'onplay', 'onplaying', 'onprogress',
        'onratechange', 'onseeked', 'onseeking', 'onstalled', 'onsuspend',
        'ontimeupdate', 'onvolumechange', 'onwaiting'
    }
    
    def __init__(self, min_content_length: int = 200):
        """
        Initialize the cleaner.
        
        Args:
            min_content_length: Minimum text length to consider valid content
        """
        self.min_content_length = min_content_length
    
    def clean_html(self, html: str) -> Optional[str]:
        """
        Clean HTML content from WeChat article.
        
        Args:
            html: Raw HTML content from WeChat article
            
        Returns:
            Cleaned HTML string or None if content is too short/invalid
        """
        if not html or not html.strip():
            return None
            
        # Parse HTML with BeautifulSoup
        soup = BeautifulSoup(html, 'lxml')
        
        # Extract main content
        content_element = self._extract_content(soup)
        if not content_element:
            return None
            
        # Clean the content
        self._remove_unwanted_elements(content_element)
        self._clean_attributes(content_element)
        self._normalize_images(content_element)
        
        # Get cleaned HTML
        cleaned_html = str(content_element)
        
        # Validate minimum length
        if self._get_text_length(cleaned_html) < self.min_content_length:
            return None
            
        return cleaned_html
    
    def _extract_content(self, soup: BeautifulSoup) -> Optional[Tag]:
        """Extract main content from the parsed HTML."""
        # Try content selectors in priority order
        for selector in self.CONTENT_SELECTORS:
            element = soup.select_one(selector)
            if element:
                return element
        
        # Fallback to body if no content selector found
        body = soup.find('body')
        if body:
            return body
            
        # Last resort: use root element
        return soup
    
    def _remove_unwanted_elements(self, element: Tag) -> None:
        """Remove script, style, and stylesheet link elements."""
        # Remove script tags
        for script in element.find_all('script'):
            script.decompose()
            
        # Remove style tags
        for style in element.find_all('style'):
            style.decompose()
            
        # Remove stylesheet links
        for link in element.find_all('link', {'rel': ['stylesheet', 'preload']}):
            if link.get('rel') == 'preload' and link.get('as') != 'style':
                continue  # Only remove preload links for styles
            link.decompose()
    
    def _clean_attributes(self, element: Tag) -> None:
        """Remove style attributes and event handlers from all elements."""
        # Get all elements including the element itself
        all_elements = [element] + element.find_all()
        
        for elem in all_elements:
            if not hasattr(elem, 'attrs') or not elem.attrs:
                continue
                
            # Collect attributes to remove
            attrs_to_remove = []
            
            for attr_name in list(elem.attrs.keys()):
                # Remove style attributes
                if attr_name.lower() == 'style':
                    attrs_to_remove.append(attr_name)
                    continue
                    
                # Remove event attributes
                if attr_name.lower() in self.EVENT_ATTRIBUTES:
                    attrs_to_remove.append(attr_name)
                    continue
            
            # Remove the attributes
            for attr in attrs_to_remove:
                if attr in elem.attrs:
                    del elem.attrs[attr]
    
    def _normalize_images(self, element: Tag) -> None:
        """Normalize img[data-src] to img[src] and remove data-src."""
        for img in element.find_all('img'):
            data_src = img.get('data-src')
            if data_src:
                # Set src from data-src
                img['src'] = data_src
                # Remove data-src
                if 'data-src' in img.attrs:
                    del img.attrs['data-src']
    
    def _get_text_length(self, html: str) -> int:
        """Get the length of text content (excluding HTML tags)."""
        # Parse again to get text content
        temp_soup = BeautifulSoup(html, 'lxml')
        text = temp_soup.get_text(strip=True)
        return len(text) if text else 0


def clean_wechat_html(html: str, min_content_length: int = 200) -> Optional[str]:
    """
    Convenience function to clean WeChat article HTML.
    
    Args:
        html: Raw HTML content from WeChat article
        min_content_length: Minimum text length to consider valid content
        
    Returns:
        Cleaned HTML string or None if content is too short/invalid
    """
    cleaner = WeChatHTMLCleaner(min_content_length=min_content_length)
    return cleaner.clean_html(html)