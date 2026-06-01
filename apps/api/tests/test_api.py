from pathlib import Path
import os
import shutil

from fastapi.testclient import TestClient

TEST_HOME = Path(__file__).resolve().parents[1] / "data" / "test-newday"
shutil.rmtree(TEST_HOME, ignore_errors=True)
os.environ["NEWDAY_HOME"] = str(TEST_HOME)

from app.main import app  # noqa: E402


def test_task_file_search_flow(tmp_path):
    with TestClient(app) as client:
        login_response = client.post(
            "/api/v1/auth/login",
            json={"username": "owner", "password": "newday-local"},
        )
        assert login_response.status_code == 200

        task_response = client.post(
            "/api/v1/tasks",
            json={
                "title": "整理 OPENCLAW 输出",
                "description": "测试任务",
                "status": "Next",
                "priority": "High",
                "source": "manual",
                "tags": ["openclaw"],
            },
        )
        assert task_response.status_code == 200
        task_id = task_response.json()["data"]["id"]

        upload_response = client.post(
            "/api/v1/files/upload",
            data={
                "logical_path": "/OPENCLAW/2026/06/Inbox/report.md",
                "source": "openclaw",
                "task_id": task_id,
                "tags": '["openclaw","report"]',
            },
            files={"file": ("report.md", b"# Report\nhello", "text/markdown")},
        )
        assert upload_response.status_code == 200
        file_id = upload_response.json()["data"]["id"]

        file_response = client.get(f"/api/v1/files/{file_id}")
        assert file_response.status_code == 200
        assert file_response.json()["data"]["linked_tasks"][0]["id"] == task_id

        versions_response = client.get(f"/api/v1/files/{file_id}/versions")
        assert versions_response.status_code == 200
        versions = versions_response.json()["data"]
        assert len(versions) == 1
        assert versions[0]["version_no"] == 1

        download_response = client.get(f"/api/v1/files/{file_id}/download")
        assert download_response.status_code == 200
        assert b"# Report" in download_response.content

        update_file_response = client.patch(
            f"/api/v1/files/{file_id}",
            json={
                "logical_path": "/OPENCLAW/2026/06/Inbox/report-renamed.md",
                "tags": ["renamed"],
            },
        )
        assert update_file_response.status_code == 200
        assert update_file_response.json()["data"]["name"] == "report-renamed.md"
        assert update_file_response.json()["data"]["tags"] == ["renamed"]

        unlink_response = client.delete(f"/api/v1/tasks/{task_id}/files/{file_id}")
        assert unlink_response.status_code == 200
        assert unlink_response.json()["data"]["linked_files"] == []

        relink_response = client.post(
            f"/api/v1/tasks/{task_id}/files",
            json={"file_id": file_id, "relation_type": "reference"},
        )
        assert relink_response.status_code == 200
        assert relink_response.json()["data"]["linked_files"][0]["relation_type"] == "reference"

        search_response = client.get("/api/v1/search", params={"q": "OPENCLAW"})
        assert search_response.status_code == 200
        assert search_response.json()["meta"]["total"] >= 1

        delete_response = client.delete(f"/api/v1/files/{file_id}")
        assert delete_response.status_code == 200
        assert client.get(f"/api/v1/files/{file_id}").status_code == 404
