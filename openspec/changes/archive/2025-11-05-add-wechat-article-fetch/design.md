# 设计/Design: WeChat Article → Cleaned HTML (MVP)

- Change ID: add-wechat-article-fetch
- Owner: TBD
- Last Updated: 2025-11-05

## 详细（中文完整版）

### 1) 背景（Context）
目标：给定一个微信公众号文章链接（域名 `mp.weixin.qq.com`），返回清洗后的“仅结构化”HTML（`content_html`），便于后续做摘要、问答和归档等任务。

非目标（MVP）：不做登录/付费内容绕过；不抽取元数据（title/author 等）；不做跨页拼接；默认不下载图片。

约束：
- 使用 uv-only 管理 Python 环境/依赖/运行。
- 在常见 MCP 客户端中运行（例如 Claude Desktop，经由 stdio 协议）。

### 2) 方案（Proposed Approach）
- 抓取/渲染：优先使用 Playwright（Chromium，无头）以拿到渲染后的完整 DOM；httpx 作为后续可选回退（未来）。
- 正文定位：优先选择常见容器 `#js_content` 或 `.rich_media_content`；若缺失，则兜底使用 `<body>`（随后进行清洗），并对最小长度做校验。
- 清洗规则：使用 BeautifulSoup4 解析渲染后的 HTML，移除 `<script>`、`<style>`、`<link rel="stylesheet">`；删除所有内联 `style` 与事件属性（如 onclick/onload 等）；将 `img[data-src]` 规范化为 `img[src]` 并删除 `data-src`。
- 输出：仅返回 `content_html`。

### 3) 参数与默认值（Parameters & Defaults）
- `url`（必填）：必须是 `mp.weixin.qq.com` 域名。
- `timeout_sec`（可选）：默认 20 秒；用于页面跳转和渲染就绪的等待上限。
- `inline_images`（可选，默认 false）：未来可开启时，仅对允许域名且在体积限制内的图片做内联；MVP 暂不启用。

### 4) 错误与降级（Errors & Degradation）
- `invalid_domain`：域名不是 `mp.weixin.qq.com`。
- `fetch_timeout`：网络/加载超过 `timeout_sec`。
- `render_failed`：浏览器渲染或选择器就绪失败。
- `empty_content`：清洗后内容过短或为空。
- `image_inline_failed`：仅在启用 inline_images 时可能出现；不影响整体结果（失败时保留原链接）。

### 5) 取舍与权衡（Trade-offs）
- Playwright vs httpx：Playwright 较重但能可靠获取动态内容（公众号依赖 JS）；httpx 更快更轻但常得不到完整内容。MVP 选 Playwright 以保证正确性；httpx 留作后续优化。
- BeautifulSoup vs selectolax：BeautifulSoup API 更成熟，属性操作更直观，文档完善；selectolax 性能更好但 API 较复杂。MVP 选择 BeautifulSoup 以保证开发效率和代码可维护性。
- 清洗强度：强力移除脚本/样式有助于安全与可移植；可能损失少量依赖样式的视觉信息，但对以文本为主的下游任务可接受。

### 6) 运维与运行（Operations）
- 本地运行（示例）：
  - uv-only：`uv run python server/app.py`
  - Claude Desktop 配置 MCP 服务器：
    - command: `uv`
    - args: `["--directory", "/abs/path/to/project", "run", "python", "server/app.py"]`
- 运行环境：需要 Playwright 的 Chromium；CI 可选择跳过慢测试。

### 7) 风险与缓解（Risks & Mitigations）
- 站点结构变化 → 提升选择器容错；兜底使用 `<body>` 并做长度校验。
- Playwright 运行时问题 → 明确错误码；后续允许回退到 httpx。
- 超长文章 → 不截断；依赖超时/资源上限；未来可考虑流式策略。

### 8) 待确认问题（Open Questions）
- `empty_content` 的最小长度阈值（建议先用 > 200 字符）。
- 启用图片内联时的域名白名单与大小上限（默认值待定）。
- 渲染就绪条件选取：网络空闲 vs 指定选择器（如 `#js_content`）。

---

## Details (English, detailed)

### 1) Context
Goal: Given a WeChat article URL (mp.weixin.qq.com), return cleaned, structure-only HTML (`content_html`) suitable for downstream summarization/Q&A/archiving.

Non-goals (MVP): login/paywall bypass, metadata extraction (title/author), multi-page stitching, image downloading by default.

Constraints:
- uv-only for Python env/deps/runs.
- Run in typical MCP clients (e.g., Claude Desktop via stdio).

### 2) Proposed Approach
- Fetch/render: Prefer Playwright (Chromium, headless) to obtain the post-rendered DOM; httpx is optional fallback for future work.
- Select content: Target common containers like `#js_content` / `.rich_media_content`. If missing, fall back to the whole body (then clean), but still enforce minimal length.
- Clean: Use BeautifulSoup4 to parse rendered HTML. Remove `<script>`, `<style>`, `<link rel="stylesheet">`; strip all inline `style` and event attributes (onclick/onload/…); normalize `img[data-src]` → `img[src]` and drop `data-src`.
- Output: Only `content_html`.

### 3) Parameters & Defaults
- `url` (required): must be `mp.weixin.qq.com`.
- `timeout_sec` (optional): default 20s; applied to page navigation and readiness wait.
- `inline_images` (optional, default false): when true (future), inline only allowed domains with size limits; otherwise out of scope for MVP.

### 4) Errors & Degradation
- `invalid_domain`: non-mp.weixin.qq.com.
- `fetch_timeout`: network stall beyond `timeout_sec`.
- `render_failed`: browser/selector readiness failure.
- `empty_content`: after cleaning, content too short or empty.
- `image_inline_failed`: only when inline_images=true (future); do not fail the whole request.

### 5) Trade-offs (brief)
- Playwright vs httpx: Playwright is heavier but reliable for dynamic content (WeChat relies on JS); httpx is faster/cheaper but often incomplete. MVP chooses Playwright for correctness, leaves httpx as a later optimization.
- BeautifulSoup vs selectolax: BeautifulSoup has more mature API and intuitive attribute manipulation; selectolax is faster but more complex. MVP chooses BeautifulSoup for development efficiency and maintainability.
- Cleaning aggressiveness: Strong stripping improves safety and portability; risk of losing some layout-dependent info is acceptable for text-centric downstream use.

### 6) Operations
- Local run (examples):
  - uv-only: `uv run python server/app.py`
  - Claude Desktop: configure MCP server with
    - command: `uv`
    - args: `["--directory", "/abs/path/to/project", "run", "python", "server/app.py"]`
- Env: Requires Chromium for Playwright; CI may skip slow tests.

### 7) Risks & Mitigations
- Site structure changes → Make selectors tolerant; fallback to body + length check.
- Playwright runtime issues → Clear error codes; allow later fallback to httpx.
- Very long articles → No truncation; rely on timeout/limits; consider streaming in future.

### 8) Open Questions
- Minimal length threshold for `empty_content` (tentative: > 200 chars?).
- Inline image allowlist and size caps (when enabled) — defaults to be decided.
- Exact readiness condition: network idle vs. specific selector (e.g., `#js_content`).
