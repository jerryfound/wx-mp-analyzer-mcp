# wechat-article Specification

## Purpose
TBD - created by archiving change add-wechat-article-fetch. Update Purpose after archive.
## Requirements
### Requirement: Provide cleaned HTML for WeChat article URLs
The system MUST expose an MCP tool that accepts a WeChat article URL (domain `mp.weixin.qq.com`), retrieves the page content, and returns a cleaned, structure-only HTML string.

#### Scenario: Valid WeChat URL returns cleaned HTML
- Given an input `url` whose hostname is `mp.weixin.qq.com`
- When the tool is invoked
- Then it returns an object with field `content_html: string`
- And the HTML MUST have scripts/styles removed (no `<script>`, `<style>`, `<link rel="stylesheet">`)
- And the HTML MUST have all inline `style` attributes and event attributes (e.g., `onclick`, `onload`) removed
- And images using `data-src` MUST be normalized to `img[src]` and the `data-src` attribute removed

#### Scenario: Non-supported domain returns error
- Given an input `url` whose hostname is NOT `mp.weixin.qq.com`
- When the tool is invoked
- Then it returns an error with a machine code `invalid_domain`

#### Scenario: Timeout while fetching or rendering
- Given a slow or unresponsive article page
- When the operation exceeds `timeout_sec` (default 10 seconds)
- Then the tool returns an error with code `fetch_timeout` (for network stall) or `render_failed` (for browser/rendering failure)

#### Scenario: Empty or too-short content
- Given the page renders without meaningful article content
- When the main content area is empty or below a minimal length threshold
- Then the tool returns an error with code `empty_content`

#### Scenario: Input validation
- Given an input missing the required `url` field or with an invalid URL string
- When the tool is invoked
- Then the tool returns a validation error before attempting fetch/render

