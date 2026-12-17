"""SQLite store: jobs (unique per platform + job id), emails already read, status history."""

from __future__ import annotations

import json
import re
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
CREATE TABLE IF NOT EXISTS answers (
    question_key TEXT PRIMARY KEY,
    question     TEXT NOT NULL,
    answer       TEXT NOT NULL,
    updated_at   TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS questions (
    platform     TEXT NOT NULL,
    job_id       TEXT NOT NULL,
    question_key TEXT NOT NULL,
    question     TEXT NOT NULL,
    kind         TEXT,
    options      TEXT,
    seen_at      TEXT NOT NULL,
    PRIMARY KEY (platform, job_id, question_key)
);
CREATE TABLE IF NOT EXISTS company_answers (
    company_key  TEXT NOT NULL,
    question_key TEXT NOT NULL,
    question     TEXT NOT NULL,
    answer       TEXT NOT NULL,
    source       TEXT NOT NULL DEFAULT 'drafted',
    approved     INTEGER NOT NULL DEFAULT 0,
    updated_at   TEXT NOT NULL,
    PRIMARY KEY (company_key, question_key)
);
"""

# answers gained source/approved (D-8); rows from before are the user's own.
MIGRATIONS = [
    ("answers", "source", "ALTER TABLE answers ADD COLUMN source TEXT NOT NULL DEFAULT 'user'"),
    ("answers", "approved",
     "ALTER TABLE answers ADD COLUMN approved INTEGER NOT NULL DEFAULT 1"),
]


def company_key(company: str) -> str:
    return " ".join(company.lower().split())


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


SENSITIVE = re.compile(r"password|passcode|verification code|security code|\botp\b"
                       r"|one[- ]time (?:code|pin|passcode)",
                       re.IGNORECASE)


def is_sensitive(text: str) -> bool:
    return bool(SENSITIVE.search(text))


def normalize_question(text: str) -> str:
    """Lowercase, collapse whitespace, strip trailing '*' (required marker)."""
    t = " ".join(text.lower().split())
    return t.rstrip("* ").strip()


class Store:
    def __init__(self, path: Path | str):
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(path))
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        for table, col, sql in MIGRATIONS:
            cols = {r["name"] for r in self.conn.execute(f"PRAGMA table_info({table})")}
            if col not in cols:
                self.conn.execute(sql)
        self.conn.commit()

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

    def log_event(self, platform: str, job_id: str, event: str, reason: str | None = None):
        """Write status_log without changing jobs.status."""
        self._log(platform, job_id, event, reason)
        self.conn.commit()

    def get_answers(self, company: str | None = None,
                    approved_only: bool = False) -> dict[str, str]:
        """General answers, overlaid by this company's answers. approved_only: for real
        submits (D-8), which must never use a draft the user has not approved."""
        cond = " WHERE approved = 1" if approved_only else ""
        out = {r["question_key"]: r["answer"]
               for r in self.conn.execute(f"SELECT question_key, answer FROM answers{cond}")}
        if company:
            q = "SELECT question_key, answer FROM company_answers WHERE company_key = ?"
            q += " AND approved = 1" if approved_only else ""
            out.update({r["question_key"]: r["answer"]
                        for r in self.conn.execute(q, (company_key(company),))})
        return out

    def set_answer(self, question: str, answer: str, source: str = "user",
                   company: str | None = None) -> bool:
        """Save an answer; return False if skipped. The user's answers are approved; drafted
        ones are not and never replace a user answer. company: scope it to that company."""
        if is_sensitive(question):
            raise ValueError("refusing to store an answer for a password/verification question")
        key = normalize_question(question)
        approved = int(source == "user")
        table, where, args = "answers", "question_key = ?", (key,)
        if company:
            table, where = "company_answers", "company_key = ? AND question_key = ?"
            args = (company_key(company), key)
        old = self.conn.execute(f"SELECT source FROM {table} WHERE {where}", args).fetchone()
        if source != "user" and old is not None and old["source"] == "user":
            return False
        if company:
            self.conn.execute(
                "INSERT OR REPLACE INTO company_answers VALUES (?, ?, ?, ?, ?, ?, ?)",
                (company_key(company), key, question.strip(), answer, source, approved, _now()))
            jobs = list(self.conn.execute(
                "SELECT q.platform, q.job_id FROM questions q JOIN jobs j"
                " USING (platform, job_id) WHERE q.question_key = ?"
                " AND lower(trim(j.company)) = ?", (key, company_key(company))))
        else:
            self.conn.execute(
                "INSERT OR REPLACE INTO answers (question_key, question, answer, updated_at,"
                " source, approved) VALUES (?, ?, ?, ?, ?, ?)",
                (key, question.strip(), answer, _now(), source, approved))
            jobs = list(self.conn.execute(
                "SELECT platform, job_id FROM questions WHERE question_key = ?", (key,)))
        for j in jobs:
            self.conn.execute(
                "DELETE FROM questions WHERE platform = ? AND job_id = ? AND question_key = ?",
                (j["platform"], j["job_id"], key))
        self.conn.commit()
        self._requeue(jobs)
        return True

    def drafts(self) -> list[dict]:
        """Answers not yet approved by the user: general and per company."""
        out = [dict(r, company_key="") for r in self.conn.execute(
            "SELECT question_key, question, answer FROM answers WHERE approved = 0")]
        out += [dict(r) for r in self.conn.execute(
            "SELECT company_key, question_key, question, answer FROM company_answers"
            " WHERE approved = 0 ORDER BY company_key")]
        return out

    def approve(self, question_key: str, company: str = "", answer: str | None = None):
        """Mark a draft approved, optionally with the user's edited text."""
        if company:
            table, where = "company_answers", "company_key = ? AND question_key = ?"
            args: tuple = (company_key(company), question_key)
        else:
            table, where, args = "answers", "question_key = ?", (question_key,)
        sets = "approved = 1, updated_at = ?" + (", answer = ?, source = 'user'"
                                                 if answer is not None else "")
        vals = (_now(),) + ((answer,) if answer is not None else ())
        self.conn.execute(f"UPDATE {table} SET {sets} WHERE {where}", vals + args)
        self.conn.commit()

    def _requeue(self, jobs) -> None:
        for j in jobs:
            left = self.conn.execute(
                "SELECT 1 FROM questions WHERE platform = ? AND job_id = ?",
                (j["platform"], j["job_id"])).fetchone()
            cur = self.conn.execute(
                "SELECT status FROM jobs WHERE platform = ? AND job_id = ?",
                (j["platform"], j["job_id"])).fetchone()
            if left is None and cur and cur["status"] == "needs-answer":
                self.set_status(j["platform"], j["job_id"], "queued", "answers complete")

    def add_pending_question(self, platform: str, job_id: str, question: str,
                             kind: str = "text", options: list[str] | None = None) -> None:
        if is_sensitive(question):
            return  # never keep password/code prompts
        self.conn.execute(
            "INSERT OR REPLACE INTO questions VALUES (?, ?, ?, ?, ?, ?, ?)",
            (platform, job_id, normalize_question(question), question.strip(), kind,
             json.dumps(options or []), _now()),
        )
        self.conn.commit()

    def clear_questions(self, platform: str, job_id: str) -> None:
        """Drop a job's pending questions (its last run ended some other way)."""
        self.conn.execute("DELETE FROM questions WHERE platform = ? AND job_id = ?",
                          (platform, job_id))
        self.conn.commit()

    def pending_questions(self) -> list[sqlite3.Row]:
        return list(self.conn.execute("SELECT * FROM questions ORDER BY seen_at"))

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
