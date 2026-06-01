from functools import lru_cache
from pathlib import Path
import os
import secrets


class Settings:
    def __init__(self) -> None:
        base_dir = Path(__file__).resolve().parents[1]
        default_home = base_dir / "data" / "newday"
        self.newday_home = Path(os.environ.get("NEWDAY_HOME", default_home)).resolve()
        self.database_path = self.newday_home / "database" / "newday.sqlite"
        self.objects_dir = self.newday_home / "storage" / "objects"
        self.temp_dir = self.newday_home / "storage" / "temp"
        self.owner_username = os.environ.get("NEWDAY_OWNER_USERNAME", "owner")
        self.owner_password = os.environ.get("NEWDAY_OWNER_PASSWORD", "newday-local")
        self.secret_key = os.environ.get("NEWDAY_SECRET_KEY", "newday-local-dev-secret")
        self.agent_token = os.environ.get("NEWDAY_AGENT_TOKEN", secrets.token_urlsafe(24))

    def ensure_dirs(self) -> None:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self.objects_dir.mkdir(parents=True, exist_ok=True)
        self.temp_dir.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_dirs()
    return settings
