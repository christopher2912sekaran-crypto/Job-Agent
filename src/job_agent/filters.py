"""Broad job filters (quantity mode, D-1): anything not excluded passes.

preferences.yaml (project root, gitignored; see preferences.example.yaml):

    exclude_title_keywords: [intern, "sales executive"]
    exclude_companies: [Some Company]
    include_title_keywords: []   # empty = every title
    locations: []                # empty = any location (default, filter off)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

from job_agent.models import Job


@dataclass(frozen=True)
class Preferences:
    exclude_title_keywords: list[str] = field(default_factory=list)
    exclude_companies: list[str] = field(default_factory=list)
    include_title_keywords: list[str] = field(default_factory=list)
    locations: list[str] = field(default_factory=list)


def load(path: Path) -> Preferences:
    if not path.exists():
        return Preferences()
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}

    def words(key: str) -> list[str]:
        return [str(w).strip().lower() for w in data.get(key) or [] if str(w).strip()]

    return Preferences(
        exclude_title_keywords=words("exclude_title_keywords"),
        exclude_companies=words("exclude_companies"),
        include_title_keywords=words("include_title_keywords"),
        locations=words("locations"),
    )


def check(job: Job, prefs: Preferences) -> str | None:
    """None if the job passes; otherwise the reason it is skipped."""
    title = job.title.lower()
    company = job.company.strip().lower()
    location = job.location.lower()
    for word in prefs.exclude_title_keywords:
        if word in title:
            return f"title has '{word}'"
    if company in prefs.exclude_companies:
        return f"company '{job.company}' excluded"
    if prefs.include_title_keywords and not any(w in title for w in prefs.include_title_keywords):
        return "title matches no include keyword"
    if prefs.locations and not any(loc in location for loc in prefs.locations):
        return f"location '{job.location}' not wanted"
    return None
