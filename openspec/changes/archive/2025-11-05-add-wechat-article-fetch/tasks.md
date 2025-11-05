## 1. Proposal Validation
- [x] 1.1 Validate: `openspec validate add-wechat-article-fetch --strict` (fix any issues before review)

## 2. Implementation (post-approval)
- [x] 2.1 Server: add MCP tool `fetch_wechat_article` (fastmcp)
- [x] 2.2 Fetcher: implement page retrieval (prefer Playwright; allow simple httpx fallback if feasible)
- [x] 2.3 Cleaner: implement HTML cleaning per spec (remove scripts/styles/events/style attrs; normalize `img[data-src]` → `img[src]`)
- [x] 2.4 Wire: integrate server → fetcher → cleaner; enforce domain check and `timeout_sec` default 20
- [x] 2.5 Tests: add unit tests for cleaner; add smoke test for fetcher (mark slow)
- [x] 2.6 Docs: update README with minimal `uv`/`uvx` run instructions and Claude Desktop config (`uv --directory ... run ...`)

## 3. Validation
- [x] 3.1 Local: run cleaner tests; optional fetcher smoke locally
- [x] 3.2 Client: verify `health_check` and `fetch_wechat_article` work in a supported MCP client (e.g., Claude Desktop)
- [x] 3.3 OpenSpec: archive change after implementation lands
