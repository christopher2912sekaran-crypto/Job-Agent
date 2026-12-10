"""Shared data shapes."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Job:
    platform: str  # "linkedin", "naukri", ...
    job_id: str  # the platform's own id
    title: str
    company: str
    location: str
    url: str  # canonical job URL, tracking stripped
    easy_apply: bool = False  # the alert said "Apply with resume & profile"
