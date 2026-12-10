"""Settings: config.local.yaml (gitignored) at the project root."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Config:
    root: Path
    gmail_account: str | None
    resume_path: Path | None
    credentials_path: Path
    token_path: Path
    db_path: Path
    preferences_path: Path
    reports_dir: Path
    browser_profile: Path


def load(root: Path = ROOT) -> Config:
    path = root / "config.local.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {}
    data = data or {}
    resume = data.get("resume_path")
    return Config(
        root=root,
        gmail_account=data.get("gmail_account"),
        resume_path=Path(resume) if resume else None,
        credentials_path=root / data.get("credentials_path", "credentials.json"),
        token_path=root / data.get("token_path", "token.json"),
        db_path=root / data.get("db_path", "data/job_agent.db"),
        preferences_path=root / data.get("preferences_path", "preferences.yaml"),
        reports_dir=root / data.get("reports_dir", "data/reports"),
        browser_profile=root / data.get("browser_profile", "browser-profile"),
    )
