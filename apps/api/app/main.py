from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, File, Form, HTTPException, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from .auth import LoginRequest, clear_session_cookie, optional_actor, require_actor, set_session_cookie
from .config import get_settings
from .database import db_session, init_db, utc_now
from .repositories import (
    create_or_version_file,
    create_task,
    file_with_details,
    link_file_to_task,
    list_files,
    list_tasks,
    parse_tags,
    response,
    task_with_details,
    update_file,
    update_task,
)
from .schemas import FileUpdate, LinkFileRequest, TaskCreate, TaskUpdate
from .storage import object_path_for_hash, persist_upload


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="NewDay API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    settings = get_settings()
    return response({"status": "ok", "home": str(settings.newday_home)})


@app.post("/api/v1/auth/login")
def api_login(payload: LoginRequest, http_response: Response):
    settings = get_settings()
    if payload.username != settings.owner_username or payload.password != settings.owner_password:
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    set_session_cookie(http_response, payload.username)
    return response({"username": payload.username})


@app.post("/api/v1/auth/logout")
def api_logout(http_response: Response):
    clear_session_cookie(http_response)
    return response({"ok": True})


@app.get("/api/v1/auth/me")
def api_me(actor: dict | None = Depends(optional_actor)):
    return response(actor or {"type": "anonymous", "name": "", "authenticated": False})


@app.get("/api/v1/tasks")
def api_list_tasks(status: str | None = None, q: str | None = None, actor: dict = Depends(require_actor)):
    with db_session() as conn:
        rows = list_tasks(conn, status=status, q=q)
        return response(rows, total=len(rows))


@app.post("/api/v1/tasks")
def api_create_task(payload: TaskCreate, actor: dict = Depends(require_actor)):
    with db_session() as conn:
        return response(create_task(conn, payload))


@app.get("/api/v1/tasks/{task_id}")
def api_get_task(task_id: str, actor: dict = Depends(require_actor)):
    with db_session() as conn:
        return response(task_with_details(conn, task_id))


@app.patch("/api/v1/tasks/{task_id}")
def api_update_task(task_id: str, payload: TaskUpdate, actor: dict = Depends(require_actor)):
    with db_session() as conn:
        return response(update_task(conn, task_id, payload))


@app.post("/api/v1/tasks/{task_id}/files")
def api_link_file(task_id: str, payload: LinkFileRequest, actor: dict = Depends(require_actor)):
    with db_session() as conn:
        return response(link_file_to_task(conn, task_id, payload.file_id, payload.relation_type))


@app.delete("/api/v1/tasks/{task_id}/files/{file_id}")
def api_unlink_file(task_id: str, file_id: str, actor: dict = Depends(require_actor)):
    with db_session() as conn:
        conn.execute("DELETE FROM task_files WHERE task_id = ? AND file_id = ?", (task_id, file_id))
        return response(task_with_details(conn, task_id))


@app.get("/api/v1/files")
def api_list_files(path: str | None = None, q: str | None = None, actor: dict = Depends(require_actor)):
    with db_session() as conn:
        rows = list_files(conn, path=path, q=q)
        return response(rows, total=len(rows))


@app.post("/api/v1/files/upload")
async def api_upload_file(
    file: UploadFile = File(...),
    logical_path: str = Form(...),
    source: str = Form("manual"),
    task_id: str | None = Form(None),
    tags: str | None = Form(None),
    summary: str = Form(""),
    actor: dict = Depends(require_actor),
):
    sha256, size, storage_path = await persist_upload(file)
    with db_session() as conn:
        item = create_or_version_file(
            conn=conn,
            logical_path=logical_path,
            mime_type=file.content_type or "application/octet-stream",
            size=size,
            sha256=sha256,
            storage_path=storage_path,
            source=source,
            tags=parse_tags(tags),
            task_id=task_id,
            summary=summary,
        )
        return response(item)


@app.get("/api/v1/files/{file_id}")
def api_get_file(file_id: str, actor: dict = Depends(require_actor)):
    with db_session() as conn:
        return response(file_with_details(conn, file_id))


@app.patch("/api/v1/files/{file_id}")
def api_update_file(file_id: str, payload: FileUpdate, actor: dict = Depends(require_actor)):
    with db_session() as conn:
        return response(update_file(conn, file_id, payload))


@app.delete("/api/v1/files/{file_id}")
def api_delete_file(file_id: str, actor: dict = Depends(require_actor)):
    with db_session() as conn:
        file_with_details(conn, file_id)
        conn.execute("UPDATE files SET deleted_at = ? WHERE id = ?", (utc_now(), file_id))
        return response({"deleted": True})


@app.get("/api/v1/files/{file_id}/versions")
def api_file_versions(file_id: str, actor: dict = Depends(require_actor)):
    with db_session() as conn:
        file_with_details(conn, file_id)
        rows = conn.execute(
            "SELECT * FROM file_versions WHERE file_id = ? ORDER BY version_no DESC",
            (file_id,),
        ).fetchall()
        return response(rows, total=len(rows))


@app.get("/api/v1/files/{file_id}/download")
def api_download_file(file_id: str, actor: dict = Depends(require_actor)):
    with db_session() as conn:
        item = file_with_details(conn, file_id)
        version = conn.execute("SELECT * FROM file_versions WHERE id = ?", (item["current_version_id"],)).fetchone()
    if not version:
        raise HTTPException(status_code=404, detail="文件版本不存在")
    return FileResponse(object_path_for_hash(version["sha256"]), filename=item["name"], media_type=item["mime_type"])


@app.get("/api/v1/files/{file_id}/versions/{version_id}/download")
def api_download_version(file_id: str, version_id: str, actor: dict = Depends(require_actor)):
    with db_session() as conn:
        item = file_with_details(conn, file_id)
        version = conn.execute(
            "SELECT * FROM file_versions WHERE id = ? AND file_id = ?",
            (version_id, file_id),
        ).fetchone()
    if not version:
        raise HTTPException(status_code=404, detail="文件版本不存在")
    return FileResponse(object_path_for_hash(version["sha256"]), filename=item["name"], media_type=version["mime_type"])


@app.get("/api/v1/search")
def api_search(q: str, actor: dict = Depends(require_actor)):
    with db_session() as conn:
        task_rows = list_tasks(conn, q=q)
        file_rows = list_files(conn, q=q)
        results = [
            {"type": "task", "id": row["id"], "title": row["title"], "snippet": row["description"], "score": 1}
            for row in task_rows
        ]
        results.extend(
            {"type": "file", "id": row["id"], "title": row["name"], "snippet": row["logical_path"], "score": 1}
            for row in file_rows
        )
        return response(results, total=len(results))


@app.post("/api/v1/agent/tasks")
def api_agent_create_task(payload: TaskCreate, actor: dict = Depends(require_actor)):
    with db_session() as conn:
        return response(create_task(conn, payload))


@app.post("/api/v1/agent/documents")
async def api_agent_upload_document(
    file: UploadFile = File(...),
    logical_path: str = Form(...),
    task_id: str | None = Form(None),
    tags: str | None = Form(None),
    summary: str = Form(""),
    actor: dict = Depends(require_actor),
):
    sha256, size, storage_path = await persist_upload(file)
    with db_session() as conn:
        item = create_or_version_file(
            conn=conn,
            logical_path=logical_path,
            mime_type=file.content_type or "application/octet-stream",
            size=size,
            sha256=sha256,
            storage_path=storage_path,
            source="openclaw",
            tags=parse_tags(tags),
            task_id=task_id,
            summary=summary,
        )
        return response(item)


@app.get("/api/v1/agent/tasks/{task_id}/context")
def api_agent_task_context(task_id: str, actor: dict = Depends(require_actor)):
    with db_session() as conn:
        return response(task_with_details(conn, task_id))
