"""SQLite store: jobs (unique per platform + job id), emails already read, status history."""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from job_agent.models import Job

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    platform     TEXT NOT NULL,
    job_id       TEXT NOT NULL,
    title        TEXT NOT NULL,
    company      TEXT NOT NULL,
    location     TEXT NOT NULL,
    url          TEXT NOT NULL,
    easy_apply   INTEGER NOT NULL DEFAULT 0,
    status       TEXT NOT NULL DEFAULT 'new',
    source_email TEXT,
    first_seen   TEXT NOT NULL,
    PRIMARY KEY (platform, job_id)
);
CREATE TABLE IF NOT EXISTS emails_read (
    email_id  TEXT PRIMARY KEY,
    sender    TEXT NOT NULL,
    subject   TEXT NOT NULL,
    jobs      INTEGER NOT NULL,
    read_at   TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS status_log (
    platform  TEXT NOT NULL,
    job_id    TEXT NOT NULL,
    status    TEXT NOT NULL,
    reason    TEXT,
    at        TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS status_log_at ON status_log (at);
"""


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class Store:
    def __init__(self, path: Path | str):
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(path))
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)

    def add_job(self, job: Job, source_email: str | None = None) -> bool:
        """Insert a job; return True if it was new."""
        cur = self.conn.execute(
            "INSERT OR IGNORE INTO jobs (platform, job_id, title, company, location, url,"
            " easy_apply, source_email, first_seen) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (job.platform, job.job_id, job.title, job.company, job.location, job.url,
             int(job.easy_apply), source_email, _now()),
        )
        if cur.rowcount == 1:
            self._log(job.platform, job.job_id, "new", source_email)
        self.conn.commit()
        return cur.rowcount == 1

    def _log(self, platform: str, job_id: str, status: str, reason: str | None) -> None:
        self.conn.execute(
            "INSERT INTO status_log VALUES (?, ?, ?, ?, ?)",
            (platform, job_id, status, reason, _now()),
        )

    def set_status(self, platform: str, job_id: str, status: str, reason: str | None = None):
        self.conn.execute(
            "UPDATE jobs SET status = ? WHERE platform = ? AND job_id = ?",
            (status, platform, job_id),
        )
        self._log(platform, job_id, status, reason)
        self.conn.commit()

    def events(self, since: str, until: str) -> list[sqlite3.Row]:
        """Status changes with since <= at < until (UTC ISO strings), joined with the job."""
        return list(
            self.conn.execute(
                "SELECT l.status, l.reason, l.at, j.* FROM status_log l"
                " JOIN jobs j USING (platform, job_id)"
                " WHERE l.at >= ? AND l.at < ? ORDER BY l.at",
                (since, until),
            )
        )

    def email_seen(self, email_id: str) -> bool:
        row = self.conn.execute("SELECT 1 FROM emails_read WHERE email_id = ?", (email_id,))
        return row.fetchone() is not None

    def mark_email(self, email_id: str, sender: str, subject: str, jobs: int) -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO emails_read VALUES (?, ?, ?, ?, ?)",
            (email_id, sender, subject, jobs, _now()),
        )
        self.conn.commit()

    def counts(self) -> dict[str, dict[str, int]]:
        out: dict[str, dict[str, int]] = {}
        for r in self.conn.execute(
            "SELECT platform, status, COUNT(*) n FROM jobs GROUP BY platform, status"
        ):
            out.setdefault(r["platform"], {})[r["status"]] = r["n"]
        return out

    def jobs(self, status: str | None = None, limit: int = 50) -> list[sqlite3.Row]:
        q = "SELECT * FROM jobs" + (" WHERE status = ?" if status else "")
        q += " ORDER BY first_seen DESC LIMIT ?"
        args = (status, limit) if status else (limit,)
        return list(self.conn.execute(q, args))
