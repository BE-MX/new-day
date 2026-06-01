# packages 目录规范

## 用途

- 存放可复用模块、SDK、CLI、MCP Server 等非单一应用代码。
- 每个子包必须有独立 `package.json` 或对应语言的包描述文件。
- 子包对 `apps/` 的访问必须通过公开 API，不直接读取应用内部实现文件。

## 命名

- 包目录使用 kebab-case，例如 `mcp-server`。
- 对外命令、环境变量、API 字段使用英文。
- 面向使用者的说明文档默认中文，必要命令保持英文。

## 验证

- JavaScript / TypeScript 包至少提供 `build` 或 `check` 脚本。
- 修改子包后必须运行该子包自己的验证命令。

