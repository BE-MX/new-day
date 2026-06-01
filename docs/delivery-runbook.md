# NewDay 交付运行说明

## 当前能力

- Owner 登录 / 退出。
- 任务创建、编辑、状态切换。
- 文件上传、下载、版本列表。
- 文件重命名 / 移动、软删除。
- 文件关联任务、取消关联。
- 统一搜索任务和文件。
- OPENCLAW / Agent 可通过 Bearer Token 调用 API。
- 提供 MCP Server，Agent 可通过标准 MCP tools 创建任务、上传文档、搜索和获取任务上下文。
- SQLite 本地存储和 hash 对象文件存储。
- 桌面端三栏工作台，移动端底部导航。

## 本地启动

Windows PowerShell：

```powershell
.\ops\start-dev.ps1
```

默认地址：

- Web: `http://127.0.0.1:5173`
- API: `http://127.0.0.1:8000`
- API Docs: `http://127.0.0.1:8000/docs`

默认本地登录：

- 用户名：`owner`
- 密码：`newday-local`

## Docker 部署

Mac mini 推荐用 Docker Compose：

```bash
cp .env.example .env
# 修改 .env 里的密码、secret、agent token、数据目录
docker compose up -d --build
```

默认地址：

- Web: `http://<mac-mini-ip>:8080`
- API Docs: `http://<mac-mini-ip>:8080/docs`

Compose 服务：

- `api`：FastAPI，数据目录挂载到 `/data`。
- `web`：Nginx 静态前端，并代理 `/api`、`/health`、`/docs` 到 `api`。

数据目录由 `.env` 中的 `NEWDAY_HOST_DATA_DIR` 控制，默认是：

```text
./data/newday
```

## 部署前必须设置

复制 `.env.example` 并按部署环境设置：

```text
NEWDAY_HOME=/Users/Shared/NewDay
NEWDAY_OWNER_USERNAME=owner
NEWDAY_OWNER_PASSWORD=<strong-password>
NEWDAY_SECRET_KEY=<random-secret>
NEWDAY_AGENT_TOKEN=<random-agent-token>
VITE_API_BASE_URL=http://<host>:8000/api/v1
NEWDAY_API_BASE_URL=http://<host>:8000/api/v1
```

Docker 部署时前端通过 Nginx 代理访问 API，`VITE_API_BASE_URL` 使用默认 `/api/v1` 即可。
`NEWDAY_API_BASE_URL` 供 MCP Server / CLI 使用，必须指向可访问的 API v1 地址。

## Mac mini 开机自启动

如果使用 Docker Compose 部署，先确保 Docker Desktop / Docker Engine 已设置为登录后启动，然后安装 LaunchAgent：

```bash
./ops/macos/install-launchd.sh
```

它会在当前 macOS 用户的 `~/Library/LaunchAgents/com.newday.compose.plist` 写入启动项，登录后执行：

```bash
docker compose up -d
```

脚本每 5 分钟重试一次，避免 Docker 刚登录时尚未就绪导致 NewDay 没有拉起。

取消自启动：

```bash
./ops/macos/uninstall-launchd.sh
```

## Agent 接入

Agent 使用 Bearer Token：

```bash
curl -H "Authorization: Bearer <NEWDAY_AGENT_TOKEN>" \
  http://<mac-mini-ip>:8080/api/v1/tasks
```

上传文件：

```bash
curl -X POST http://<mac-mini-ip>:8080/api/v1/agent/documents \
  -H "Authorization: Bearer <NEWDAY_AGENT_TOKEN>" \
  -F "logical_path=/OPENCLAW/2026/06/Inbox/report.md" \
  -F "tags=[\"openclaw\",\"report\"]" \
  -F "file=@report.md;type=text/markdown"
```

MCP Server：

```bash
cd packages/mcp-server
npm install
npm run build
NEWDAY_API_BASE_URL=http://<mac-mini-ip>:8080/api/v1 \
NEWDAY_AGENT_TOKEN=<NEWDAY_AGENT_TOKEN> \
npm start
```

可用 MCP tools：

- `newday_create_task`：创建任务。
- `newday_update_task_status`：更新任务状态。
- `newday_upload_document`：从本地路径上传文档。
- `newday_search`：搜索任务和文件。
- `newday_link_document_to_task`：把文档关联到任务。
- `newday_get_task_context`：获取任务详情和关联文档。

接入桌面 Agent 时，把启动命令配置成 `node packages/mcp-server/dist/index.js`，并在该 MCP 进程环境变量里设置 `NEWDAY_API_BASE_URL` 和 `NEWDAY_AGENT_TOKEN`。MCP Server 不保存 token，只在调用 API 时作为 Bearer Token 透传。

## 备份

macOS / Linux：

```bash
NEWDAY_HOME=./data/newday NEWDAY_BACKUP_ROOT=./backups ./ops/backup.sh
```

Windows PowerShell：

```powershell
.\ops\backup.ps1 -NewDayHome .\data\newday -BackupRoot .\backups
```

备份内容：

- SQLite 数据库。
- `storage/objects` 文件对象。

恢复时先停止服务，解压备份，把 `database/` 和 `storage/objects/` 放回 `NEWDAY_HOME`。

Mac mini 定时备份：

```bash
./ops/macos/install-backup-launchd.sh
```

默认每天 02:30 执行一次备份，源目录是 `./data/newday`，备份输出到 `./backups`。

取消定时备份：

```bash
./ops/macos/uninstall-backup-launchd.sh
```

## 验证命令

后端：

```powershell
cd apps\api
.\.venv\Scripts\python -m pytest -q
```

前端：

```powershell
cd apps\web-prototype
npm run build
```

MCP Server：

```powershell
cd packages\mcp-server
$env:NEWDAY_AGENT_TOKEN="<same-token-as-api>"
npm run check
```

macOS 运维脚本语法：

```bash
bash -n ops/macos/install-launchd.sh
bash -n ops/macos/uninstall-launchd.sh
bash -n ops/macos/install-backup-launchd.sh
bash -n ops/macos/uninstall-backup-launchd.sh
```

## 当前交付风险

- 全文搜索暂时是字段搜索，不含 PDF/DOCX 正文解析。
- Agent token 当前通过环境变量配置，还没有 Web 管理界面。
- MCP Server 已提供 stdio 版本，但还没有桌面端一键配置。
