from typing import Literal

from pydantic import BaseModel, Field


TaskStatus = Literal["Inbox", "Next", "Doing", "Done", "Archived"]
Priority = Literal["High", "Medium", "Low"]
Source = Literal["manual", "openclaw", "cli", "mcp"]
RelationType = Literal["reference", "input", "output"]


class ApiMeta(BaseModel):
    request_id: str


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = ""
    status: TaskStatus = "Inbox"
    priority: Priority = "Medium"
    due_at: str | None = None
    source: Source = "manual"
    tags: list[str] = []


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    status: TaskStatus | None = None
    priority: Priority | None = None
    due_at: str | None = None
    tags: list[str] | None = None


class FileUpdate(BaseModel):
    logical_path: str | None = None
    name: str | None = None
    tags: list[str] | None = None
    summary: str | None = None


class LinkFileRequest(BaseModel):
    file_id: str
    relation_type: RelationType = "reference"

