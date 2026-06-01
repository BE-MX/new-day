# NewDay MCP Server

NewDay MCP Server exposes the local NewDay API to OPENCLAW, desktop AI clients, and other MCP-compatible agents.

## Requirements

- Node.js 20+
- NewDay API running and reachable
- `NEWDAY_AGENT_TOKEN` configured with the same value as the API process

## Environment

```bash
NEWDAY_API_BASE_URL=http://127.0.0.1:8000/api/v1
NEWDAY_AGENT_TOKEN=<same-token-as-api>
```

## Local Run

```bash
npm install
npm run build
NEWDAY_AGENT_TOKEN=<same-token-as-api> npm start
```

## Tools

- `newday_create_task`: create a task.
- `newday_update_task_status`: update task status.
- `newday_upload_document`: upload a local file path into NewDay document storage.
- `newday_search`: search tasks and files.
- `newday_link_document_to_task`: link a file to a task.
- `newday_get_task_context`: fetch task details and linked documents.

