# Change: Add WeChat article fetch tool

## Why
Users need to input a WeChat article URL and receive the article content as a cleaned, structure-only HTML document suitable for downstream processing (summarization, Q&A, archiving).

## What Changes
- Add a new MCP tool `fetch_wechat_article` that:
  - accepts a `url` to a page on `mp.weixin.qq.com`
  - fetches and renders the page, then cleans the HTML to remove scripts/styles/inline events and normalize images
  - returns `content_html` (cleaned structural HTML) as the only output field
- Add new spec capability `wechat-article` documenting requirements and scenarios
- Do not implement code in this proposal stage; provide tasks for later implementation

## Impact
- Affected specs: `wechat-article` (new)
- Affected code (future): server tool wiring, fetcher, cleaner modules
