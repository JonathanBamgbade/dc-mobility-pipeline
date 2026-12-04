from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_BIKESHARE_BASE_URL = "https://s3.amazonaws.com/capitalbikeshare-data"


@dataclass(frozen=True)
class Settings:
    pg_host: str
    pg_port: int
    pg_user: str
    pg_password: str
    pg_db: str
    bikeshare_base_url: str
    data_dir: Path

    @property
    def dsn(self) -> str:
        return (
            f"host={self.pg_host} port={self.pg_port} dbname={self.pg_db} "
            f"user={self.pg_user} password={self.pg_password}"
        )


def get_settings() -> Settings:
    return Settings(
        pg_host=os.getenv("POSTGRES_HOST", "localhost"),
        pg_port=int(os.getenv("POSTGRES_PORT", "5432")),
        pg_user=os.getenv("POSTGRES_USER", "dcpipe"),
        pg_password=os.getenv("POSTGRES_PASSWORD", "dcpipe"),
        pg_db=os.getenv("POSTGRES_DB", "warehouse"),
        bikeshare_base_url=os.getenv("BIKESHARE_BASE_URL", DEFAULT_BIKESHARE_BASE_URL),
        data_dir=Path(os.getenv("DATA_DIR", "data/downloads")),
    )
