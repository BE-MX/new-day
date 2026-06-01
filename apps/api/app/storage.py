from pathlib import PurePosixPath
import hashlib
import shutil
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile

from .config import get_settings


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid4().hex[:16]}"


def normalize_logical_path(logical_path: str) -> str:
    if not logical_path or not logical_path.startswith("/"):
        raise HTTPException(status_code=400, detail="逻辑路径必须以 / 开头")
    path = PurePosixPath(logical_path)
    parts = path.parts
    if ".." in parts or "." in parts:
        raise HTTPException(status_code=400, detail="逻辑路径不能包含 . 或 ..")
    if any(not part.strip() for part in parts[1:]):
        raise HTTPException(status_code=400, detail="逻辑路径不能包含空路径段")
    return "/" + "/".join(parts[1:])


def object_path_for_hash(sha256: str) -> Path:
    settings = get_settings()
    return settings.objects_dir / sha256[:2] / sha256[2:4] / sha256


async def persist_upload(upload: UploadFile) -> tuple[str, int, str]:
    settings = get_settings()
    temp_path = settings.temp_dir / new_id("upload")
    digest = hashlib.sha256()
    size = 0

    with temp_path.open("wb") as temp_file:
        while chunk := await upload.read(1024 * 1024):
            size += len(chunk)
            digest.update(chunk)
            temp_file.write(chunk)

    sha256 = digest.hexdigest()
    object_path = object_path_for_hash(sha256)
    object_path.parent.mkdir(parents=True, exist_ok=True)
    if not object_path.exists():
        shutil.move(str(temp_path), object_path)
    else:
        temp_path.unlink(missing_ok=True)

    return sha256, size, str(object_path.relative_to(settings.newday_home))
