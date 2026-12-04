import sqlite3
from pathlib import Path


class Database:
    def __init__(self, path: str):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return conn

    def _initialize(self) -> None:
        with self._connect() as conn:
            columns = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(release_prompts)").fetchall()
            }
            if columns and "release_key" not in columns:
                conn.execute("ALTER TABLE release_prompts RENAME TO release_prompts_legacy")

            conn.execute("""
                CREATE TABLE IF NOT EXISTS release_prompts (
                    release_key TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    release_id TEXT NOT NULL,
                    tag_name TEXT NOT NULL,
                    release_name TEXT NOT NULL,
                    release_url TEXT NOT NULL,
                    release_body TEXT,
                    status TEXT NOT NULL DEFAULT 'pending'
                )
            """)

    def add_pending_release(self, project_id: str, release: dict) -> bool:
        release_key = f"{project_id}:{release['id']}"
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT OR IGNORE INTO release_prompts "
                "(release_key, project_id, release_id, tag_name, release_name, release_url, release_body, status) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, 'pending')",
                (
                    release_key,
                    project_id,
                    str(release["id"]),
                    release["tag_name"],
                    release.get("name") or release["tag_name"],
                    release["html_url"],
                    release.get("body") or "",
                ),
            )
            return cur.rowcount > 0

    def mark_release_status(self, project_id: str, release_id: str, status: str) -> None:
        release_key = f"{project_id}:{release_id}"
        with self._connect() as conn:
            conn.execute(
                "UPDATE release_prompts SET status = ? WHERE release_key = ?",
                (status, release_key),
            )
