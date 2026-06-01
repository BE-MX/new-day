# 个人 AI 管理平台 MVP 需求与技术架构建议

## 1. 结论

MVP 不建议从 Nextcloud 二开开始。最合适的路线是自研一个轻量平台：文件管理、任务管理、文档关联、Agent 接入都围绕个人 AI 工作流设计，底层直接使用 Mac mini 本地文件系统，并通过 API/MCP/CLI 对 OPENCLAW 和其他 Agent 开放。

前端建议使用 Vue 3 + TypeScript + Vite + Element Plus 起步，必要时封装一层业务组件库。这样比纯 React 视觉稿更规范，长期维护、移动端适配、后台表单/表格/目录树/权限状态都更省心。

后端建议使用 Python FastAPI + SQLite 起步，保留迁移到 PostgreSQL 的路径。文件内容检索用 Meilisearch 或 Tantivy/SQLite FTS 分阶段实现。MCP Server 作为独立包挂在后端 API 上，不直接耦合 Web 前端。

## 2. 产品定位

这个平台不是传统 NAS，也不是完整知识库。它的本质是个人 AI 工作流控制台：

- OPENCLAW 和其他 Agent 自动产出文件。
- 平台负责接收、归档、检索、版本管理和下载。
- 用户在 Web 和移动端快速找到文件、看到任务、处理状态。
- 外部 Agent 可以通过稳定 API/MCP/CLI 写入任务和文件。

## 3. MVP 成功标准

MVP 上线后应满足：

- 5 秒内可以定位最近生成的 OPENCLAW 文件。
- 手机浏览器可以完成查看任务、标记完成、下载文件。
- OPENCLAW 可以通过 API 推送文件和任务，不需要人工移动文件。
- 一个任务可以关联多个文档，一个文档可以被多个任务引用。
- 文件误覆盖时可以回到历史版本。
- 平台能在 Mac mini 上长期运行，重启后自动恢复服务。

## 4. 用户角色

MVP 只支持单用户：

- Owner：亮哥本人，拥有全部文件、任务、配置、Agent token 管理权限。
- Agent：OPENCLAW 或其他自动化工具，只能通过 token 调用指定 API。

暂不做多用户、团队空间、复杂权限、公开分享链接。

## 5. 核心场景

### 5.1 OPENCLAW 自动归档

OPENCLAW 生成文档后调用平台 API：

- 上传文件。
- 指定来源、目录、任务、标签。
- 平台写入文件仓库。
- 平台创建文件版本记录。
- 平台建立任务和文件关联。

用户影响：不再手动整理 AI 输出，平台天然知道文件从哪里来、关联哪个任务。

### 5.2 Web 端检索和下载

用户登录 Web：

- 按目录浏览文件。
- 按关键词、来源、标签、时间、任务过滤。
- 查看文件详情、版本历史、关联任务。
- 下载当前版本或历史版本。

用户影响：把“找文件”从翻目录变成搜索和筛选。

### 5.3 手动上传文件

用户在 Web 端选择目录上传：

- 支持拖拽上传。
- 支持选择已有任务关联。
- 自动生成版本记录。
- 自动提取基础元数据。

用户影响：非 OPENCLAW 文件也能进入同一套管理体系。

### 5.4 任务管理

任务来源有两种：

- Agent 推送任务。
- 用户手动创建任务。

任务支持：

- 标题、描述、状态、优先级、截止日期。
- 关联文件。
- 标签。
- 来源。
- 创建时间和更新时间。

MVP 状态流：

- Inbox：刚进入，未整理。
- Next：下一步要做。
- Doing：进行中。
- Done：已完成。
- Archived：归档。

用户影响：任务不是孤立待办，而是能直接连到任务所需资料。

## 6. 功能范围

### 6.1 文件管理

MVP 必须做：

- 目录树浏览。
- 文件列表。
- 上传、下载、删除、重命名、移动。
- 文件详情页。
- 文件版本历史。
- 基础预览：PDF、图片、Markdown、文本。
- 标签和来源标记。
- 任务关联。

暂不做：

- 在线 Office 编辑。
- 多人协作编辑。
- 公网分享链接。
- 回收站高级策略。
- 大规模对象存储。

### 6.2 文件版本

版本策略：

- 同一路径重复上传时创建新版本，不直接覆盖。
- 每个版本保存文件 hash、大小、创建时间、来源、操作者。
- 默认展示最新版本。
- 支持下载历史版本。

存储建议：

```text
storage/
  objects/
    ab/cd/{sha256}
  workspace/
    documents/
      ...
```

数据库保存逻辑路径和版本关系，物理文件按 hash 存储，减少重复文件。

### 6.3 搜索

MVP 搜索分两层：

- 第一阶段：数据库字段搜索，覆盖文件名、任务名、标签、来源、时间。
- 第二阶段：接入全文索引，覆盖 PDF、Markdown、TXT、DOCX 的内容。

全文检索建议单独做异步索引任务，避免上传文件时卡住用户。

### 6.4 任务管理

MVP 必须做：

- 任务列表。
- 状态切换。
- 新建、编辑、归档。
- 任务详情。
- 任务关联文件。
- Agent 推送任务。

暂不做：

- 复杂项目管理。
- 甘特图。
- 团队协作。
- 工时统计。
- 自动排期。

### 6.5 Agent / API / MCP

MVP 必须提供：

- REST API：文件上传、任务创建、任务更新、查询文件、查询任务。
- Agent token：为 OPENCLAW 分配独立 token。
- MCP Server：暴露任务和文件工具。
- Webhook：未来用于任务状态变化通知。

MCP 工具建议：

- `create_task`
- `update_task_status`
- `upload_document`
- `search_documents`
- `link_document_to_task`
- `get_task_context`

用户影响：OPENCLAW 不需要模拟浏览器操作，直接走标准接口。

### 6.6 CLI

MVP 可做最小 CLI：

```bash
newday upload ./report.md --task task_123 --tag openclaw
newday task create "整理竞品资料" --priority high
newday search "合同模板"
```

CLI 不直接操作数据库，只调用后端 API。

## 7. 信息架构

主导航建议：

- Today：今日任务和最近文件。
- Tasks：任务管理。
- Files：文件管理。
- Search：统一搜索。
- Agents：Agent token、接入日志、API 示例。
- Settings：路径、备份、索引、账号设置。

首页不做营销式大屏。打开后直接进入可操作工作台。

## 8. UI 设计方向

整体风格建议：安静、专业、密度适中，有工具感，不做花哨后台。

### 8.1 视觉原则

- 主色不要只用蓝紫渐变，避免像模板站。
- 使用浅色为主、深色可选。
- 列表、目录树、详情面板要清晰，不要卡片套卡片。
- 信息密度高，但留足行距和状态标识。
- 所有关键操作都有明确反馈：上传中、索引中、关联成功、版本已创建。

### 8.2 桌面端布局

Files 页面：

```text
左侧目录树 | 中间文件列表 | 右侧详情面板
```

Tasks 页面：

```text
左侧状态/标签筛选 | 中间任务列表 | 右侧任务详情和关联文件
```

Today 页面：

```text
上方搜索框
左侧今日任务
右侧最近文件 / OPENCLAW 最新产出
```

### 8.3 移动端布局

移动端不照搬三栏：

- 底部导航：Today、Tasks、Files、Search。
- 文件详情用抽屉或单独页面。
- 任务状态切换使用分段控件。
- 下载、关联、更多操作放入菜单。

### 8.4 组件规范

建议统一用 Element Plus 做基础组件：

- 表格、表单、树、上传、弹窗、抽屉、标签、分页、空状态。
- 自定义业务组件只封装高频场景：FileList、TaskList、VersionTimeline、AgentTokenPanel。

原因：个人长期维护时，规范比“每页都很惊艳”更重要。漂亮可以通过主题、间距、图标、布局和动效实现，不要依赖大量一次性 CSS。

## 9. 技术架构建议

### 9.1 推荐架构

```mermaid
flowchart TD
  User["Web / Mobile Browser"] --> Web["Vue 3 PWA"]
  CLI["CLI"] --> API["FastAPI Backend"]
  Agent["OPENCLAW / Agents"] --> API
  MCP["MCP Server"] --> API
  Web --> API
  API --> DB["SQLite"]
  API --> Storage["Local File Storage"]
  API --> Search["Search Index"]
  API --> Jobs["Background Worker"]
  Jobs --> Search
  Jobs --> Storage
```

### 9.2 前端

推荐：

- Vue 3
- TypeScript
- Vite
- Pinia
- Vue Router
- Element Plus
- PWA 支持移动端安装

为什么：

- Vue + Element Plus 对后台管理类产品更规整。
- 任务、文件、表单、表格、目录树都是 Element Plus 的强项。
- 比 KIMI 常见的 React 视觉稿更容易形成长期组件规范。
- PWA 能先覆盖移动端，不急着做原生 App。

不建议 MVP 用：

- 纯 React + 大量自定义 UI：视觉可能好，但长期维护依赖个人审美和 CSS 纪律。
- Nuxt：如果没有 SEO 和服务端渲染需求，MVP 会多一层复杂度。
- 原生移动 App：当前场景 PWA 足够，原生端会拖慢验证。

### 9.3 后端

推荐：

- Python FastAPI
- SQLAlchemy 或 SQLModel
- Alembic
- SQLite WAL
- Background worker：Arq / RQ / Dramatiq 任选其一

为什么：

- FastAPI 自动生成 OpenAPI，对 Agent、CLI、MCP 接入友好。
- Python 生态适合文档解析、OCR、AI 流水线。
- SQLite 对单用户 Mac mini 足够，部署和备份简单。
- WAL 模式适合读多写少的个人平台。

后续升级：

- 文件量和并发上来后迁移 PostgreSQL。
- 搜索量上来后接 Meilisearch。
- 文档解析复杂后单独拆 worker 服务。

### 9.4 存储

推荐使用本地文件系统，不直接依赖 Nextcloud 数据目录。

目录建议：

```text
/Users/Shared/NewDay/
  storage/
    objects/
    previews/
    temp/
  database/
    newday.sqlite
  backups/
  logs/
```

为什么：

- Mac mini 本地部署最简单。
- 文件真实存在，不被平台锁死。
- 数据库保存元数据和版本关系，文件系统保存原始文件。
- 备份可以直接打包数据库和 storage。

### 9.5 搜索

MVP 阶段：

- SQLite 字段搜索。
- 文件内容解析后入 `document_texts` 表。
- 必要时用 SQLite FTS5。

增强阶段：

- Meilisearch 做全文搜索和 typo-tolerant 查询。
- 后台任务异步抽取 PDF/DOCX/Markdown/TXT 内容。

不建议一开始上 Elasticsearch，维护成本不匹配个人平台。

### 9.6 MCP

MCP Server 建议独立成 `packages/mcp-server`：

- 不直接读写数据库。
- 只调用后端 REST API。
- 每个 Agent 用独立 token。

为什么：

- Web、CLI、MCP 共用一套权限和业务规则。
- 后端是唯一事实源，避免多入口写坏数据。
- 未来换 MCP SDK 或扩展工具不会影响核心系统。

### 9.7 CLI

CLI 建议独立成 `packages/cli`：

- Node.js 或 Python 都可以。
- 为了和 MCP TypeScript SDK 复用，可优先 Node.js。
- 只做轻量命令，不承载业务逻辑。

## 10. 数据模型草案

### 10.1 files

- `id`
- `logical_path`
- `name`
- `mime_type`
- `size`
- `current_version_id`
- `source`
- `created_at`
- `updated_at`
- `deleted_at`

### 10.2 file_versions

- `id`
- `file_id`
- `sha256`
- `storage_path`
- `size`
- `version_no`
- `created_by`
- `created_at`
- `note`

### 10.3 tasks

- `id`
- `title`
- `description`
- `status`
- `priority`
- `due_at`
- `source`
- `created_at`
- `updated_at`
- `archived_at`

### 10.4 task_files

- `task_id`
- `file_id`
- `relation_type`
- `created_at`

### 10.5 tags

- `id`
- `name`
- `color`

### 10.6 taggings

- `tag_id`
- `target_type`
- `target_id`

### 10.7 agent_tokens

- `id`
- `name`
- `token_hash`
- `scopes`
- `last_used_at`
- `created_at`
- `revoked_at`

## 11. API 草案

### 11.1 Auth

- `POST /api/auth/login`
- `POST /api/auth/logout`
- `GET /api/auth/me`

### 11.2 Files

- `GET /api/files`
- `POST /api/files/upload`
- `GET /api/files/{id}`
- `PATCH /api/files/{id}`
- `DELETE /api/files/{id}`
- `GET /api/files/{id}/download`
- `GET /api/files/{id}/versions`
- `GET /api/files/{id}/versions/{version_id}/download`

### 11.3 Tasks

- `GET /api/tasks`
- `POST /api/tasks`
- `GET /api/tasks/{id}`
- `PATCH /api/tasks/{id}`
- `POST /api/tasks/{id}/files`
- `DELETE /api/tasks/{id}/files/{file_id}`

### 11.4 Search

- `GET /api/search?q=...`

### 11.5 Agents

- `POST /api/agent/files`
- `POST /api/agent/tasks`
- `PATCH /api/agent/tasks/{id}`
- `GET /api/agent/tasks/{id}/context`

## 12. 部署建议

Mac mini 上用 Docker Compose：

- `web`: 静态前端或 Nginx。
- `api`: FastAPI。
- `worker`: 文档解析和索引。
- `search`: Meilisearch，可选。

MVP 可以先不拆太细：

```text
api + worker + sqlite + local storage
```

启动方式：

- `docker compose up -d`
- macOS 开机自启用 launchd 或 Docker Desktop 自启。

备份策略：

- 每天备份 SQLite。
- 每天增量备份 storage。
- 每周生成一次完整归档。
- 备份文件不放 Git。

## 13. 安全边界

MVP 必须做：

- 登录认证。
- Agent token hash 存储。
- token scope 控制。
- 上传文件大小限制。
- 上传路径规范化，禁止 `../` 路径穿越。
- 下载接口鉴权。
- 操作日志。

暂不做：

- 企业级 RBAC。
- SSO。
- 多租户隔离。

## 14. 里程碑

### M1：文件底座

- 登录。
- 目录浏览。
- 上传/下载。
- 文件版本。
- 文件详情。

验收：手动上传同名文件后，能看到两个版本并下载旧版本。

### M2：任务和关联

- 任务列表。
- 任务详情。
- 状态切换。
- 文件关联任务。

验收：一个任务可以关联多个文件，文件详情能反查关联任务。

### M3：Agent 接入

- Agent token。
- Agent 上传文件。
- Agent 创建任务。
- Agent 建立任务文件关联。

验收：OPENCLAW 通过 API 完成一次任务和文档归档，不需要人工操作。

### M4：搜索和移动端

- 统一搜索。
- 移动端 PWA 适配。
- PDF/Markdown/TXT 预览。

验收：手机浏览器可搜索文件、查看任务、下载文档。

### M5：MCP 和 CLI

- MCP Server。
- CLI 上传、建任务、搜索。

验收：Agent 能通过 MCP 查询任务上下文并上传文档。

## 15. 不建议做的事

- 不建议把 Nextcloud 当底层框架二开。它适合做成熟网盘，不适合做轻量 AI 工作台。
- 不建议一开始做多用户权限。你的核心场景是个人平台，权限复杂度会拖慢 MVP。
- 不建议先做原生 App。移动端 PWA 足够验证体验。
- 不建议一开始上 Kubernetes、Elasticsearch、对象存储。Mac mini 单机部署不需要这套复杂度。
- 不建议让 MCP/CLI 直接写数据库。所有入口都应该走 API。

## 16. 技术选型表

| 模块 | MVP 推荐 | 后续可升级 | 选择理由 |
|---|---|---|---|
| Web | Vue 3 + Vite + TypeScript | Nuxt | 后台型产品维护简单，组件规范强 |
| UI | Element Plus | 自建业务组件库 | 表格、树、上传、表单成熟 |
| State | Pinia | TanStack Query for Vue | 简单清晰 |
| Backend | FastAPI | 拆分服务 | OpenAPI 友好，适合 Agent |
| DB | SQLite WAL | PostgreSQL | 单用户部署简单 |
| ORM | SQLAlchemy/SQLModel | SQLAlchemy Core | Python 生态成熟 |
| Search | SQLite FTS5 | Meilisearch | 先简单，后续增强体验 |
| Worker | RQ/Arq/Dramatiq | Celery | MVP 不需要重型队列 |
| MCP | 独立 MCP Server | 多工具包 | 与核心 API 解耦 |
| CLI | Node.js/Python CLI | 发布 npm/pip | 只做 API 客户端 |
| Deploy | Docker Compose | systemd/launchd 优化 | Mac mini 易维护 |

## 17. 下一步

下一步应先定三个规范，再开始实现：

1. 文件存储规范：逻辑路径、版本策略、删除策略。
2. API 规范：Agent 怎么上传文件、创建任务、关联文档。
3. UI 规范：三栏布局、移动端导航、组件命名和状态反馈。

这三个定清楚后，再进入原型设计和代码实现。

## 18. 参考来源

- Vue 官方文档：推荐新项目使用 Vite，并提供 TypeScript、测试、Lint 等工程化建议。
- Vite 官方文档：说明其开发体验和构建定位。
- Element Plus 官方设计原则：一致性、反馈、效率、可控性。
- FastAPI 官方文档：自动 API 文档、OpenAPI、类型校验、安全认证、后台任务等能力。
- SQLite 官方 WAL 文档：说明 WAL 模式适合提升读写并发体验。
- Meilisearch 官方文档：适合自托管全文搜索和容错搜索。
- MCP 官方文档：用于给外部 Agent 暴露工具和上下文。
