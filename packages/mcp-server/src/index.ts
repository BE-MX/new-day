#!/usr/bin/env node
import { readFile, stat } from "node:fs/promises";
import { basename } from "node:path";

import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";

type ApiEnvelope<T> = {
  data: T;
  meta?: {
    request_id?: string;
    total?: number;
    [key: string]: unknown;
  };
};

type TaskStatus = "Inbox" | "Next" | "Doing" | "Done" | "Archived";
type Priority = "High" | "Medium" | "Low";
type RelationType = "reference" | "input" | "output";

type TaskPayload = {
  title: string;
  description?: string;
  status?: TaskStatus;
  priority?: Priority;
  due_at?: string | null;
  source?: "mcp";
  tags?: string[];
};

type TaskUpdatePayload = {
  status?: TaskStatus;
  title?: string;
  description?: string;
  priority?: Priority;
  due_at?: string | null;
  tags?: string[];
};

const statusSchema = z.enum(["Inbox", "Next", "Doing", "Done", "Archived"]);
const prioritySchema = z.enum(["High", "Medium", "Low"]);
const relationSchema = z.enum(["reference", "input", "output"]);

const config = {
  apiBaseUrl: (process.env.NEWDAY_API_BASE_URL ?? "http://127.0.0.1:8000/api/v1").replace(/\/+$/, ""),
  agentToken: process.env.NEWDAY_AGENT_TOKEN ?? "",
};

function requireConfig(): void {
  if (!config.agentToken) {
    throw new Error("NEWDAY_AGENT_TOKEN is required. It must match the NewDay API process token.");
  }
}

function toolText(data: unknown): { content: Array<{ type: "text"; text: string }> } {
  return {
    content: [
      {
        type: "text",
        text: JSON.stringify(data, null, 2),
      },
    ],
  };
}

async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  requireConfig();
  const headers = new Headers(init.headers);
  headers.set("Authorization", `Bearer ${config.agentToken}`);

  if (init.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`${config.apiBaseUrl}${path}`, {
    ...init,
    headers,
  });

  const contentType = res.headers.get("content-type") ?? "";
  const payload = contentType.includes("application/json") ? await res.json() : await res.text();

  if (!res.ok) {
    throw new Error(`NewDay API ${res.status}: ${typeof payload === "string" ? payload : JSON.stringify(payload)}`);
  }

  return (payload as ApiEnvelope<T>).data;
}

function optionalString(value: string | undefined): string | undefined {
  const trimmed = value?.trim();
  return trimmed ? trimmed : undefined;
}

const server = new McpServer({
  name: "newday-mcp-server",
  version: "0.1.0",
});

server.registerTool(
  "newday_create_task",
  {
    title: "Create NewDay task",
    description: "Create a personal task in NewDay.",
    inputSchema: {
      title: z.string().min(1).max(200),
      description: z.string().optional(),
      status: statusSchema.default("Inbox"),
      priority: prioritySchema.default("Medium"),
      due_at: z.string().optional(),
      tags: z.array(z.string()).default([]),
    },
  },
  async (args) => {
    const payload: TaskPayload = {
      title: args.title,
      description: args.description ?? "",
      status: args.status,
      priority: args.priority,
      due_at: optionalString(args.due_at) ?? null,
      source: "mcp",
      tags: args.tags,
    };
    const task = await apiRequest("/agent/tasks", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    return toolText(task);
  },
);

server.registerTool(
  "newday_update_task_status",
  {
    title: "Update NewDay task status",
    description: "Update the status of an existing NewDay task.",
    inputSchema: {
      task_id: z.string().min(1),
      status: statusSchema,
    },
  },
  async (args) => {
    const payload: TaskUpdatePayload = { status: args.status };
    const task = await apiRequest(`/tasks/${encodeURIComponent(args.task_id)}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
    return toolText(task);
  },
);

server.registerTool(
  "newday_upload_document",
  {
    title: "Upload NewDay document",
    description: "Upload a local file into NewDay document storage.",
    inputSchema: {
      file_path: z.string().min(1),
      logical_path: z.string().min(1),
      task_id: z.string().optional(),
      tags: z.array(z.string()).default([]),
      summary: z.string().optional(),
      mime_type: z.string().optional(),
    },
  },
  async (args) => {
    const fileInfo = await stat(args.file_path);
    if (!fileInfo.isFile()) {
      throw new Error(`file_path is not a file: ${args.file_path}`);
    }

    const form = new FormData();
    const bytes = await readFile(args.file_path);
    const blob = new Blob([bytes], { type: optionalString(args.mime_type) ?? "application/octet-stream" });
    form.append("file", blob, basename(args.file_path));
    form.append("logical_path", args.logical_path);
    form.append("tags", JSON.stringify(args.tags));
    form.append("summary", args.summary ?? "");
    const taskId = optionalString(args.task_id);
    if (taskId) {
      form.append("task_id", taskId);
    }

    const file = await apiRequest("/agent/documents", {
      method: "POST",
      body: form,
    });
    return toolText(file);
  },
);

server.registerTool(
  "newday_search",
  {
    title: "Search NewDay",
    description: "Search NewDay tasks and files.",
    inputSchema: {
      query: z.string().min(1),
    },
  },
  async (args) => {
    const results = await apiRequest(`/search?q=${encodeURIComponent(args.query)}`);
    return toolText(results);
  },
);

server.registerTool(
  "newday_link_document_to_task",
  {
    title: "Link NewDay document to task",
    description: "Link an uploaded file to a NewDay task.",
    inputSchema: {
      task_id: z.string().min(1),
      file_id: z.string().min(1),
      relation_type: relationSchema.default("reference"),
    },
  },
  async (args) => {
    const task = await apiRequest(`/tasks/${encodeURIComponent(args.task_id)}/files`, {
      method: "POST",
      body: JSON.stringify({
        file_id: args.file_id,
        relation_type: args.relation_type,
      }),
    });
    return toolText(task);
  },
);

server.registerTool(
  "newday_get_task_context",
  {
    title: "Get NewDay task context",
    description: "Fetch a task with its tags and linked documents.",
    inputSchema: {
      task_id: z.string().min(1),
    },
  },
  async (args) => {
    const task = await apiRequest(`/agent/tasks/${encodeURIComponent(args.task_id)}/context`);
    return toolText(task);
  },
);

async function main(): Promise<void> {
  requireConfig();

  if (process.argv.includes("--check")) {
    console.log(
      JSON.stringify(
        {
          status: "ok",
          apiBaseUrl: config.apiBaseUrl,
          tools: [
            "newday_create_task",
            "newday_update_task_status",
            "newday_upload_document",
            "newday_search",
            "newday_link_document_to_task",
            "newday_get_task_context",
          ],
        },
        null,
        2,
      ),
    );
    return;
  }

  const transport = new StdioServerTransport();
  await server.connect(transport);
}

main().catch((error: unknown) => {
  const message = error instanceof Error ? error.message : String(error);
  console.error(message);
  process.exit(1);
});
