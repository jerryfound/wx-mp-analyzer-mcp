## Python 环境与依赖管理（uv-only）

本项目对 Python 环境与依赖管理采用严格的 uv-only 策略：

- 所有与 Python 相关的初始化、依赖变更、锁定与执行操作，必须通过 uv 完成（示例：`uv init`、`uv add/remove`、`uv lock`、`uv run`、`uv sync`）。
- 禁止手动创建或直接编辑 `pyproject.toml`、`requirements*.txt` 等文件；如需变更依赖或脚本，请以 uv 子命令驱动生成或更新配置。
- 评审约定：若 PR 出现对上述文件的手工编辑，将被退回并要求改用 uv 命令生成对应变更。

采用该策略可确保依赖可复现、锁文件一致、以及本地与 CI 环境的行为统一。

# Project Context

## Purpose
本项目构建一个基于 MCP 的微信公众号文章解析服务：AI 客户端将文章链接交给 AI，AI 通过该 MCP 拉取并解析文章内容，并输出便于处理的结果（含可用于后续处理的纯文本）。

目标是将冗长、样式复杂的公众号文章可靠抓取并标准化为易读的纯文本，便于后续的摘要、问答与存档。

## Tech Stack
- Language/Runtime: Python 3.12
- MCP Framework: fastmcp（基于官方 mcp SDK）
- Dependency & Env: uv（创建虚拟环境、安装与锁定依赖）
- Headless Browser: Playwright（Chromium 无头渲染，获取完整 DOM）
- HTTP 客户端：httpx（可选；在无需渲染时的轻量抓取）
- HTML 解析/清洗：BeautifulSoup4 + lxml（CSS 选择器提取，成熟稳定的 API）
- HTML 去噪策略：渲染后仅保留结构性 HTML 标签；删除 <script>、<style>、<link rel="stylesheet"> 等 JS/CSS 标签，并移除所有内联事件属性（onclick/onload 等）与 style 属性

## Project Conventions

### Code Style
仅使用 Ruff 统一代码风格与质量：
- Lint/格式化/导入排序：Ruff（`ruff check` + `ruff format`）
- 配置：`pyproject.toml`（或 `ruff.toml`）集中管理；默认规则为 Ruff 推荐集，必要时最小化豁免
- 类型：优先使用类型注解（Python 3.12 原生类型标注）；公共函数要求显式返回类型
- 命名：模块与文件用下划线小写，类用帕斯卡命名，常量全大写下划线
- 行为：CI 阶段要求通过 Ruff 检查与格式化（提交前本地执行）

### Architecture Patterns
轻分层设计（B）：将 MCP 层、抓取层与清洗层解耦，便于后续替换与扩展。

- mcp server（接口层）
	- 基于 fastmcp 暴露工具（tool），如 `fetch_wechat_article(url)`。
	- 负责参数校验、错误包装与统一输出（见 Data Contract）。
	- 不含业务细节，只编排调用 fetcher 与 cleaner。

- fetcher（抓取层）
	- 使用 Playwright（Chromium 无头模式）加载页面，等待主要内容稳定。
	- 输出完整 HTML 字符串（包括渲染后的 DOM）。
	- 可选提供 httpx 快速抓取实现，用于后续在不需要渲染时替换/回退。

- cleaner（清洗层）
	- 使用 selectolax 解析渲染后的 HTML。
	- 删除 `<script>`、`<style>`、`<link rel="stylesheet">`，移除所有事件属性与 `style` 属性，仅保留结构性标签。
	- 规范化图片：将 `img[data-src]` 的地址迁移到 `img[src]`（若 `src` 为空或为占位则覆盖），并移除 `data-src` 属性；不下载图片、不改动其它资源。
	- 返回 `content_html`（符合 Data Contract）。

数据流
`mcp server (tool)` → 调用 `fetcher.render(url)` → 得到 `html` → `cleaner.clean(html)` → 返回 `content_html`

错误与重试（初版）
- 对于网络/超时/渲染失败：返回带错误码的 message（不做复杂重试）。
- 当获取到的正文过短或为空：返回提示（后续版本再考虑回退与重试策略）。

目录建议（最小）
- `server/`（fastmcp 入口与工具定义）
- `fetcher/`（playwright 与可选 httpx 实现）
- `cleaner/`（selectolax 清洗实现）


### Testing Strategy
测试采用 pytest，初版聚焦关键路径，保证可回归、成本可控。

- 测试框架：pytest
- 覆盖范围：
	- cleaner 单元测试：验证删除 `<script>/<style>/<link rel="stylesheet">`、移除所有事件属性与 `style` 属性；确保输出 `content_html` 仅含结构性标签且段落完整。
	- cleaner 单元测试（图片）：`img[data-src]` → `img[src]` 规范化生效，并移除 `data-src` 属性。
	- fetcher 冒烟测试：基于 Playwright 渲染获取 HTML，验证能返回非空页面；标记为慢测（可在 CI 中跳过或条件执行）。
- 覆盖率：初版不设覆盖率门槛；后续稳定后再引入阈值。
- 运行策略：本地默认执行全部单测；CI 可只跑快速单测（例如 cleaner），对 Playwright 冒烟测试按环境条件启用。

### Git Workflow
Trunk-based（主干开发）：以 `main` 为中心，特性以短分支提交，小步快合并。

- 分支：从 `main` 切出 `feat/*`、`fix/*` 短分支，PR 合并回 `main` 后分支可删除。
- 提交规范：Conventional Commits（例：`feat: add wechat fetch tool`，`fix(cleaner): strip style attrs`）。
- 合并前检查：
	- 必须通过 Ruff（lint 与 format）
	- 必须通过 pytest（允许跳过 Playwright 慢测，或在具备浏览器环境的 CI 中条件执行）
- 发布与版本：使用轻量标签与变更日志（按需），版本策略遵循 SemVer（初版可用 `0.y.z`）。
- Hotfix：从 `main` 切 `hotfix/*`，修复后直接合回 `main` 并打标签。

#### Architecture Evolution（架构演进指引）
- 何时需要 proposal（OpenSpec 变更提案）：
	- 模块边界/层次调整（例如合并/拆分 fetcher、cleaner 或新增缓存层）
	- 抓取/清洗策略切换（httpx ↔ Playwright、清洗规则大改）
	- 对外行为/数据契约变化（Data Contract 的字段/语义变更）
- 步骤（简要）：
	1) 选择 `change-id`（如 `update-architecture-modular-cleaner`）
	2) 在 `openspec/changes/<id>/` 创建 `proposal.md`、`tasks.md`，必要时 `design.md`
	3) 在提案中说明对 `Architecture Patterns` 的具体增删改以及为何需要
	4) 审批通过后实施，并同步更新本文件的相关小节
	5) 部署后归档到 `openspec/changes/archive/`
- 轻微不改行为的重构（仅内部组织与命名）：可直接更新本文件并在 PR 中说明，无需提案

### Data Contract（输出约定）
- 输出字段：仅 `content_html`（字符串）。
- 含义：经 Playwright 渲染后获取完整 DOM，再进行清洗，仅保留结构性 HTML 标签；删除 `<script>`、`<style>`、`<link rel="stylesheet">` 等 JS/CSS 标签，并移除所有事件属性（如 `onclick`、`onload` 等）与 `style` 属性。
	同时规范化图片：将 `img[data-src]` 的真实地址迁移到 `img[src]`，并移除 `data-src` 属性（不下载图片）。
 - 当 `inline_images=true`：
 	- 对允许域名（如 `mmbiz.qpic.cn`、`mp.weixin.qq.com`）的图片尝试下载并内联为 `data:` URL（base64），直接写入 `img[src]`。
 	- 对单图与总下载量设置保护上限（实现时设定默认值，例如单图 ≤ 2MB，总量 ≤ 10MB）；超过上限或下载失败则保留原链接。
- 目标：得到可读、可解析的“纯结构 HTML”，便于后续摘要/问答/存档。
- 备注：初版不返回纯文本 `content_text` 或元数据（title/author/published_at）；如后续需要再增补。

### Tool Contract（工具约定）
- Tool: `fetch_wechat_article`
- Inputs:
	- `url`: string，必填；微信公众号文章链接（例如 `https://mp.weixin.qq.com/...`）
	- `timeout_sec`: number，可选，默认 10；页面较慢时可增大此值（通常无需显式指定）
 	- `inline_images`: boolean，可选，默认 false；若为 true，则尝试将图片下载并内联为 `data:` URL（仅限允许域名，失败则保留原链接）
- Output:
	- `content_html`: string；清洗后的结构性 HTML（详见 Data Contract）
- 说明：MCP 客户端会根据工具的 JSON Schema 展示参数；即使用户不指定 `timeout_sec`，也会使用默认值。

- 约束（Scope）：仅支持域名 `mp.weixin.qq.com`。当 `url` 的域名不匹配时，返回错误（见下）。
- 错误码（初版建议）：
	- `invalid_domain`：URL 域名不被支持
	- `fetch_timeout`：超时未获取到页面
	- `render_failed`：Playwright 渲染失败
	- `empty_content`：渲染成功但正文为空或过短
 	- `image_inline_failed`：开启 `inline_images=true` 时，部分或全部图片内联失败（默认仅记录并保留原链接，不中断流程）


## Domain Context
本服务专注于“微信公众号文章”的获取与清洗。典型路径：用户在 AI 客户端粘贴微信文章链接 → AI 调用 MCP 工具 `fetch_wechat_article` → `fetcher` 用 Playwright 渲染并返回完整 HTML → `cleaner` 删除 JS/CSS 与内联样式/事件，仅保留结构性标签 → 返回 `content_html` 给 AI 作后续摘要、问答或存档。

范围与假设
- 仅支持 `mp.weixin.qq.com` 域名的文章链接（初版不做跨站点适配）。
- 正文通常位于 `#js_content`（或 `.rich_media_content`）等容器中。
 - 图片多为懒加载（常见 `data-src`）；已将 `data-src` 规范化为 `img[src]`；默认不下载图片，除非显式开启 `inline_images=true` 才做内联尝试。

小词汇表（Glossary）
- 公众号文章：发布在 `mp.weixin.qq.com` 的内容页面
- `js_content`：正文容器的常见 `id`（具体以页面为准）
- 懒加载 `data-src`：图片真实地址存放在 `data-src` 属性
- 纯结构 HTML：移除 CSS/JS 与内联样式/事件后的 HTML，只保留语义/结构标签
- MCP tool：MCP 协议下对外暴露的工具（此处为 `fetch_wechat_article`）

## Important Constraints
初版的最小约束（A）：
- 仅处理用户提供的 URL；域名必须是 `mp.weixin.qq.com`，其余域名直接返回 `invalid_domain` 错误。
- 不登录、不绕过付费或验证内容；不处理需要账户态或额外授权的页面。
- 超时：默认 `timeout_sec = 10`；不做自动重试（失败直接返回对应错误码，如 `fetch_timeout`/`render_failed`）。
- 仅返回清洗后的 `content_html`；不做跨页抓取。
- 外部资源：默认不下载任何外部资源；若 `inline_images=true`，仅对图片做内联尝试（受域名白名单与体积上限限制）。
- 清洗后移除脚本与样式（`<script>/<style>/<link rel="stylesheet">`、所有事件属性、`style` 属性），并将 `img[data-src]` 规范化为 `img[src]`（不改变图片实际内容）。
- 长文支持：不对内容长度做截断；在可用内存/执行时间允许范围内，完整返回清洗后的 HTML。

## External Dependencies
与运行相关的外部依赖（服务/系统）：
- 网络访问：直接联网访问 `https://mp.weixin.qq.com`（当前不要求代理）。
- 目标站点：微信公众平台文章（`mp.weixin.qq.com`）。
- 浏览器运行时：Playwright（Chromium）；需要环境允许安装并运行无头浏览器（建议安装常用 CJK 字体以提升渲染一致性）。
- 凭据与密钥：无（不需要登录态、API Key 或 Cookie）。
- 代理（可选预留）：未来可支持 `HTTPS_PROXY`/`HTTP_PROXY`/`NO_PROXY` 环境变量，但初版不启用。
