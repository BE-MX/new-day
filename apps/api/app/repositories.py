from pathlib import PurePosixPath
import json
import sqlite3

from fastapi import HTTPException

from .database import utc_now
from .storage import new_id, normalize_logical_path


def response(data, request_id: str = "req_local", **meta):
    return {"data": data, "meta": {"request_id": request_id, **meta}}


def get_tags(conn: sqlite3.Connection, target_type: str, target_id: str) -> list[str]:
    rows = conn.execute(
        """
        SELECT tags.name
        FROM taggings
        JOIN tags ON tags.id = taggings.tag_id
        WHERE taggings.target_type = ? AND taggings.target_id = ?
        ORDER BY tags.name
        """,
        (target_type, target_id),
    ).fetchall()
    return [row["name"] for row in rows]


def replace_tags(conn: sqlite3.Connection, target_type: str, target_id: str, tags: list[str]) -> None:
    conn.execute("DELETE FROM taggings WHERE target_type = ? AND target_id = ?", (target_type, target_id))
    for raw_name in tags:
        name = raw_name.strip()
        if not name:
            continue
        row = conn.execute("SELECT id FROM tags WHERE name = ?", (name,)).fetchone()
        tag_id = row["id"] if row else new_id("tag")
        if not row:
            conn.execute("INSERT INTO tags (id, name) VALUES (?, ?)", (tag_id, name))
        conn.execute(
            "INSERT OR IGNORE INTO taggings (tag_id, target_type, target_id) VALUES (?, ?, ?)",
            (tag_id, target_type, target_id),
        )


def task_with_details(conn: sqlite3.Connection, task_id: str) -> dict:
    task = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    linked_files = conn.execute(
        """
        SELECT files.id, files.name, files.logical_path, task_files.relation_type
        FROM task_files
        JOIN files ON files.id = task_files.file_id
        WHERE task_files.task_id = ? AND files.deleted_at IS NULL
        ORDER BY task_files.created_at DESC
        """,
        (task_id,),
    ).fetchall()
    task["tags"] = get_tags(conn, "task", task_id)
    task["linked_files"] = linked_files
    return task


def file_with_details(conn: sqlite3.Connection, file_id: str) -> dict:
    file_row = conn.execute("SELECT * FROM files WHERE id = ? AND deleted_at IS NULL", (file_id,)).fetchone()
    if not file_row:
        raise HTTPException(status_code=404, detail="文件不存在")
    linked_tasks = conn.execute(
        """
        SELECT tasks.id, tasks.title, tasks.status, task_files.relation_type
        FROM task_files
        JOIN tasks ON tasks.id = task_files.task_id
        WHERE task_files.file_id = ?
        ORDER BY task_files.created_at DESC
        """,
        (file_id,),
    ).fetchall()
    file_row["tags"] = get_tags(conn, "file", file_id)
    file_row["linked_tasks"] = linked_tasks
    return file_row


def list_tasks(conn: sqlite3.Connection, status: str | None = None, q: str | None = None) -> list[dict]:
    clauses = []
    params: list[str] = []
    if status:
        clauses.append("status = ?")
        params.append(status)
    if q:
        clauses.append("(title LIKE ? OR description LIKE ? OR source LIKE ?)")
        pattern = f"%{q}%"
        params.extend([pattern, pattern, pattern])
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = conn.execute(f"SELECT * FROM tasks {where} ORDER BY updated_at DESC", params).fetchall()
    for row in rows:
        row["tags"] = get_tags(conn, "task", row["id"])
        row["file_count"] = conn.execute("SELECT COUNT(*) AS count FROM task_files WHERE task_id = ?", (row["id"],)).fetchone()["count"]
    return rows


def create_task(conn: sqlite3.Connection, payload) -> dict:
    now = utc_now()
    task_id = new_id("task")
    conn.execute(
        """
        INSERT INTO tasks (id, title, description, status, priority, due_at, source, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (task_id, payload.title, payload.description, payload.status, payload.priority, payload.due_at, payload.source, now, now),
    )
    replace_tags(conn, "task", task_id, payload.tags)
    return task_with_details(conn, task_id)


def update_task(conn: sqlite3.Connection, task_id: str, payload) -> dict:
    task_with_details(conn, task_id)
    updates = payload.model_dump(exclude_unset=True)
    tags = updates.pop("tags", None)
    if updates:
        assignments = ", ".join(f"{key} = ?" for key in updates)
        conn.execute(f"UPDATE tasks SET {assignments}, updated_at = ? WHERE id = ?", [*updates.values(), utc_now(), task_id])
    if tags is not None:
        replace_tags(conn, "task", task_id, tags)
    return task_with_details(conn, task_id)


def update_file(conn: sqlite3.Connection, file_id: str, payload) -> dict:
    file_with_details(conn, file_id)
    updates = payload.model_dump(exclude_unset=True)
    tags = updates.pop("tags", None)

    if "logical_path" in updates and updates["logical_path"] is not None:
        normalized_path = normalize_logical_path(updates["logical_path"])
        duplicate = conn.execute(
            "SELECT id FROM files WHERE logical_path = ? AND id != ? AND deleted_at IS NULL",
            (normalized_path, file_id),
        ).fetchone()
        if duplicate:
            raise HTTPException(status_code=409, detail="目标路径已存在文件")
        updates["logical_path"] = normalized_path
        updates["name"] = PurePosixPath(normalized_path).name

    if "name" in updates and updates["name"] is not None:
        updates["name"] = updates["name"].strip()
        if not updates["name"]:
            raise HTTPException(status_code=400, detail="文件名不能为空")

    if updates:
        assignments = ", ".join(f"{key} = ?" for key in updates)
        conn.execute(f"UPDATE files SET {assignments}, updated_at = ? WHERE id = ?", [*updates.values(), utc_now(), file_id])
    if tags is not None:
        replace_tags(conn, "file", file_id, tags)
    return file_with_details(conn, file_id)


def list_files(conn: sqlite3.Connection, path: str | None = None, q: str | None = None) -> list[dict]:
    clauses = ["deleted_at IS NULL"]
    params: list[str] = []
    if path:
        normalized = normalize_logical_path(path)
        clauses.append("logical_path LIKE ?")
        params.append(f"{normalized.rstrip('/')}/%")
    if q:
        clauses.append("(name LIKE ? OR logical_path LIKE ? OR source LIKE ? OR summary LIKE ?)")
        pattern = f"%{q}%"
        params.extend([pattern, pattern, pattern, pattern])
    rows = conn.execute(
        f"SELECT * FROM files WHERE {' AND '.join(clauses)} ORDER BY updated_at DESC",
        params,
    ).fetchall()
    for row in rows:
        row["tags"] = get_tags(conn, "file", row["id"])
    return rows


def create_or_version_file(
    conn: sqlite3.Connection,
    logical_path: str,
    mime_type: str,
    size: int,
    sha256: str,
    storage_path: str,
    source: str,
    tags: list[str],
    task_id: str | None,
    summary: str = "",
) -> dict:
    now = utc_now()
    normalized_path = normalize_logical_path(logical_path)
    name = PurePosixPath(normalized_path).name
    existing = conn.execute("SELECT * FROM files WHERE logical_path = ? AND deleted_at IS NULL", (normalized_path,)).fetchone()

    if existing:
        latest = conn.execute(
            "SELECT * FROM file_versions WHERE file_id = ? ORDER BY version_no DESC LIMIT 1",
            (existing["id"],),
        ).fetchone()
        if latest and latest["sha256"] == sha256:
            file_id = existing["id"]
        else:
            version_no = (latest["version_no"] if latest else 0) + 1
            version_id = new_id("fver")
            conn.execute(
                """
                INSERT INTO file_versions (id, file_id, sha256, storage_path, size, version_no, mime_type, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (version_id, existing["id"], sha256, storage_path, size, version_no, mime_type, now),
            )
            conn.execute(
                """
                UPDATE files
                SET current_version_id = ?, size = ?, mime_type = ?, source = ?, status = 'ready', summary = ?, updated_at = ?
                WHERE id = ?
                """,
                (version_id, size, mime_type, source, summary, now, existing["id"]),
            )
            file_id = existing["id"]
    else:
        file_id = new_id("file")
        version_id = new_id("fver")
        conn.execute(
            """
            INSERT INTO files (id, logical_path, name, mime_type, size, source, status, summary, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, 'ready', ?, ?, ?)
            """,
            (file_id, normalized_path, name, mime_type, size, source, summary, now, now),
        )
        conn.execute(
            """
            INSERT INTO file_versions (id, file_id, sha256, storage_path, size, version_no, mime_type, created_at)
            VALUES (?, ?, ?, ?, ?, 1, ?, ?)
            """,
            (version_id, file_id, sha256, storage_path, size, mime_type, now),
        )
        conn.execute("UPDATE files SET current_version_id = ? WHERE id = ?", (version_id, file_id))

    replace_tags(conn, "file", file_id, tags)
    if task_id:
        link_file_to_task(conn, task_id, file_id, "output")
    return file_with_details(conn, file_id)


def link_file_to_task(conn: sqlite3.Connection, task_id: str, file_id: str, relation_type: str) -> dict:
    task_with_details(conn, task_id)
    file_with_details(conn, file_id)
    conn.execute(
        """
        INSERT INTO task_files (task_id, file_id, relation_type, created_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(task_id, file_id) DO UPDATE SET relation_type = excluded.relation_type
        """,
        (task_id, file_id, relation_type, utc_now()),
    )
    return task_with_details(conn, task_id)


def parse_tags(raw_tags: str | None) -> list[str]:
    if not raw_tags:
        return []
    try:
        data = json.loads(raw_tags)
    except json.JSONDecodeError:
        cleaned = raw_tags.strip().removeprefix("[").removesuffix("]")
        data = [tag.strip().strip("\"'") for tag in cleaned.split(",")]
    if not isinstance(data, list):
        raise HTTPException(status_code=400, detail="tags 必须是 JSON 数组或逗号分隔字符串")
    return [str(tag).strip() for tag in data if str(tag).strip()]
