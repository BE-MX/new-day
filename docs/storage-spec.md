# 文件存储规范

## 1. 结论

平台使用“数据库管理元数据 + 本地文件系统保存对象”的模式。用户看到的是逻辑目录，系统实际保存的是按 `sha256` 分布的不可变对象。

不要让 OPENCLAW 或其他 Agent 直接写平台内部 `storage/objects/`。所有外部写入必须走 API，由平台负责生成版本、索引、任务关联和审计记录。

## 2. 存储根目录

Mac mini 默认目录：

```text
/Users/Shared/NewDay/
  storage/
    objects/
    previews/
    imports/
    temp/
  database/
    newday.sqlite
  backups/
  logs/
```

目录说明：

- `storage/objects/`：真实文件对象，按 hash 存储，不直接暴露给用户。
- `storage/previews/`：PDF 首页图、图片缩略图、文本预览缓存。
- `storage/imports/`：可选的外部导入暂存区，只由导入任务读取。
- `storage/temp/`：上传和解析过程中的临时文件。
- `database/`：SQLite 数据库。
- `backups/`：数据库和文件对象备份。
- `logs/`：系统日志、Agent 调用日志、索引日志。

## 3. 逻辑路径

用户看到的路径是逻辑路径，保存在数据库中：

```text
/OPENCLAW/2026/06/任务名称/report.md
/Manual/合同/模板/contract-template.docx
/Archive/2026/Q2/...
```

规则：

- 逻辑路径必须以 `/` 开头。
- 路径分隔符统一使用 `/`，即使部署在 macOS。
- 禁止 `..`、空路径段、控制字符。
- 文件名保留原始名称，但内部另存 `normalized_name` 用于搜索。
- 同一路径重复上传不覆盖旧内容，只创建新版本。

## 4. 物理对象

真实文件按内容 hash 保存：

```text
storage/objects/
  ab/
    cd/
      abcdef...sha256
```

规则：

- 对象一旦写入，不再修改。
- 相同 hash 的文件只保存一份。
- 文件版本表引用对象路径。
- 删除文件时不立刻删除对象，先软删除元数据。
- 后续可做垃圾回收任务，清理无引用对象。

## 5. 版本策略

每个逻辑文件有多个版本：

- `files` 表代表逻辑文件。
- `file_versions` 表代表一次具体内容。
- `files.current_version_id` 指向当前版本。

创建新版本的条件：

- 同一逻辑路径上传了不同 hash 的文件。
- 用户手动选择“替换当前文件”。
- Agent 上传时指定 `upsert_mode=create_version`。

不创建新版本的条件：

- 同一逻辑路径上传了完全相同 hash 的文件。
- 此时只记录一次重复上传事件，不改变版本号。

版本号规则：

```text
v1, v2, v3...
```

版本记录字段：

- 文件 hash。
- 文件大小。
- MIME 类型。
- 来源：`manual`、`openclaw`、`cli`、`mcp`。
- 创建者：`owner` 或 Agent 名称。
- 创建时间。
- 上传备注。

## 6. 删除策略

MVP 使用软删除：

- 删除文件：设置 `files.deleted_at`。
- 删除任务关联：删除 `task_files` 关联记录。
- 删除版本：MVP 暂不支持单独删除版本。

用户影响：误删后可以做恢复，不会立刻丢数据。

后续增强：

- 回收站。
- 永久删除。
- 无引用对象垃圾回收。
- 删除前自动生成备份快照。

## 7. OPENCLAW 写入规范

OPENCLAW 上传文件时必须提供：

- `file`：文件二进制。
- `logical_path`：目标逻辑路径。
- `source`：固定为 `openclaw`。

建议提供：

- `task_id` 或 `task_external_id`。
- `tags`。
- `summary`。
- `origin_ref`：OPENCLAW 内部来源引用。

默认归档路径：

```text
/OPENCLAW/{yyyy}/{mm}/{task_slug}/{filename}
```

如果没有任务：

```text
/OPENCLAW/{yyyy}/{mm}/Inbox/{filename}
```

## 8. 预览和索引

上传成功后立即返回结果，不等待全文解析。

后台任务异步执行：

- 生成缩略图。
- 提取 PDF、Markdown、TXT、DOCX 文本。
- 写入 `document_texts`。
- 更新搜索索引。

文件状态：

- `uploaded`：已上传。
- `processing`：预览或索引中。
- `ready`：可搜索和预览。
- `failed`：解析失败，但原文件仍可下载。

## 9. 备份策略

MVP 最小备份：

- 每日备份 SQLite。
- 每日同步 `storage/objects/` 增量变更。
- 每周生成完整归档。

备份命名：

```text
backups/
  daily/
    newday-db-2026-06-01.sqlite
  weekly/
    newday-full-2026-W23.tar.zst
```

恢复优先级：

1. 先恢复数据库。
2. 再恢复对象目录。
3. 运行一致性检查，找出缺失对象或孤立对象。

## 10. 不做事项

MVP 不做：

- 直接暴露物理文件路径给前端。
- 让 Agent 直接写数据库。
- 让 Agent 直接写 `storage/objects/`。
- 多用户共享目录。
- 分布式对象存储。
- 文件实时同步客户端。

