# API 规范

## 1. 结论

后端 API 是唯一业务入口。Web、移动端 PWA、CLI、MCP Server、OPENCLAW 都只调用 API，不直接访问数据库或内部文件目录。

API 风格使用 REST + JSON，文件上传使用 `multipart/form-data`。所有响应统一结构，所有写操作记录审计日志。

## 2. 基础约定

基础路径：

```text
/api/v1
```

认证方式：

- Web：登录后使用 HttpOnly Session Cookie。
- Agent / CLI / MCP：使用 Bearer Token。

请求头：

```http
Authorization: Bearer nd_agent_xxx
Content-Type: application/json
```

文件上传使用：

```http
Content-Type: multipart/form-data
```

时间格式：

```text
ISO 8601 UTC
2026-06-01T08:30:00Z
```

ID 格式：

```text
file_...
fver_...
task_...
agent_...
tag_...
```

## 3. 响应结构

成功响应：

```json
{
  "data": {},
  "meta": {
    "request_id": "req_..."
  }
}
```

列表响应：

```json
{
  "data": [],
  "meta": {
    "request_id": "req_...",
    "page": 1,
    "page_size": 50,
    "total": 120
  }
}
```

错误响应：

```json
{
  "error": {
    "code": "FILE_NOT_FOUND",
    "message": "文件不存在或已被删除",
    "details": {}
  },
  "meta": {
    "request_id": "req_..."
  }
}
```

错误原则：

- `message` 面向用户或调用方，可直接展示。
- `code` 面向程序处理，稳定不随文案变化。
- 不在错误中泄露内部路径、token、堆栈。

## 4. 权限模型

MVP 两类身份：

- `owner`：Web 登录用户，拥有全部权限。
- `agent`：外部 Agent，通过 token 调用受限接口。

Agent token scope：

- `files:read`
- `files:write`
- `tasks:read`
- `tasks:write`
- `search:read`
- `links:write`

OPENCLAW 默认 scope：

```text
files:read files:write tasks:read tasks:write search:read links:write
```

## 5. Auth API

### 登录

```http
POST /api/v1/auth/login
```

请求：

```json
{
  "username": "owner",
  "password": "..."
}
```

### 当前用户

```http
GET /api/v1/auth/me
```

### 退出登录

```http
POST /api/v1/auth/logout
```

## 6. Files API

### 文件列表

```http
GET /api/v1/files?path=/OPENCLAW/2026/06&page=1&page_size=50
```

支持过滤：

- `path`
- `q`
- `tag`
- `source`
- `task_id`
- `mime_type`
- `created_from`
- `created_to`

### 文件详情

```http
GET /api/v1/files/{file_id}
```

返回：

```json
{
  "data": {
    "id": "file_...",
    "logical_path": "/OPENCLAW/2026/06/report.md",
    "name": "report.md",
    "mime_type": "text/markdown",
    "size": 10240,
    "source": "openclaw",
    "current_version_id": "fver_...",
    "status": "ready",
    "tags": ["openclaw", "report"],
    "linked_tasks": []
  }
}
```

### 上传文件

```http
POST /api/v1/files/upload
```

`multipart/form-data` 字段：

- `file`：文件。
- `logical_path`：逻辑路径。
- `source`：`manual`、`openclaw`、`cli`、`mcp`。
- `task_id`：可选。
- `tags`：可选，JSON 字符串。
- `upsert_mode`：`create_version` 或 `reject_if_exists`。

默认：

```text
upsert_mode=create_version
```

### 下载当前版本

```http
GET /api/v1/files/{file_id}/download
```

### 文件版本列表

```http
GET /api/v1/files/{file_id}/versions
```

### 下载历史版本

```http
GET /api/v1/files/{file_id}/versions/{version_id}/download
```

### 更新文件元数据

```http
PATCH /api/v1/files/{file_id}
```

允许修改：

- `logical_path`
- `name`
- `tags`
- `summary`

### 删除文件

```http
DELETE /api/v1/files/{file_id}
```

执行软删除。

## 7. Tasks API

### 任务列表

```http
GET /api/v1/tasks?status=next&page=1&page_size=50
```

支持过滤：

- `status`
- `priority`
- `tag`
- `source`
- `q`
- `due_from`
- `due_to`

### 创建任务

```http
POST /api/v1/tasks
```

请求：

```json
{
  "title": "整理 OPENCLAW 输出文档",
  "description": "检查并归档本周生成的资料",
  "status": "inbox",
  "priority": "medium",
  "due_at": "2026-06-03T10:00:00Z",
  "source": "manual",
  "tags": ["openclaw"]
}
```

### 任务详情

```http
GET /api/v1/tasks/{task_id}
```

### 更新任务

```http
PATCH /api/v1/tasks/{task_id}
```

允许修改：

- `title`
- `description`
- `status`
- `priority`
- `due_at`
- `tags`

### 关联文件

```http
POST /api/v1/tasks/{task_id}/files
```

请求：

```json
{
  "file_id": "file_...",
  "relation_type": "reference"
}
```

`relation_type` 可选：

- `reference`：参考资料。
- `input`：任务输入。
- `output`：任务产出。

### 取消关联

```http
DELETE /api/v1/tasks/{task_id}/files/{file_id}
```

## 8. Search API

统一搜索：

```http
GET /api/v1/search?q=合同&types=file,task&page=1&page_size=20
```

返回结果按类型区分：

```json
{
  "data": [
    {
      "type": "file",
      "id": "file_...",
      "title": "contract-template.docx",
      "snippet": "合同模板...",
      "score": 0.91
    }
  ]
}
```

MVP 搜索顺序：

1. 文件名、任务名、标签。
2. 文档正文。
3. 来源和路径。

## 9. Agent API

Agent API 本质复用核心 API，但提供更适合自动化的入口。

### Agent 上传文档

```http
POST /api/v1/agent/documents
```

`multipart/form-data` 字段：

- `file`
- `logical_path`
- `task_external_id`
- `task_id`
- `tags`
- `summary`
- `origin_ref`

行为：

- 如果提供 `task_id`，直接关联。
- 如果提供 `task_external_id` 且任务不存在，可自动创建 Inbox 任务。
- 上传完成后返回 `file_id`、`version_id`、`task_id`。

### Agent 创建任务

```http
POST /api/v1/agent/tasks
```

请求：

```json
{
  "external_id": "openclaw_task_001",
  "title": "分析竞品资料",
  "description": "来自 OPENCLAW",
  "priority": "high",
  "tags": ["openclaw", "research"]
}
```

### 获取任务上下文

```http
GET /api/v1/agent/tasks/{task_id}/context
```

返回：

- 任务详情。
- 关联文件列表。
- 文件摘要。
- 最近版本。

## 10. MCP 工具映射

MCP Server 不直接处理业务，只调用 API。

工具映射：

| MCP Tool | API |
|---|---|
| `create_task` | `POST /api/v1/agent/tasks` |
| `update_task_status` | `PATCH /api/v1/tasks/{task_id}` |
| `upload_document` | `POST /api/v1/agent/documents` |
| `search_documents` | `GET /api/v1/search` |
| `link_document_to_task` | `POST /api/v1/tasks/{task_id}/files` |
| `get_task_context` | `GET /api/v1/agent/tasks/{task_id}/context` |

## 11. API 设计禁区

MVP 不做：

- GraphQL。
- 多版本 API 并行。
- 复杂 RBAC。
- Agent 直接拿临时文件路径。
- API 返回内部物理路径。
- MCP 工具直接读写数据库。

