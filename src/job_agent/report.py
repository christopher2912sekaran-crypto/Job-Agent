"""Daily report: what happened on one local day, built from the status history."""

from __future__ import annotations

from collections import Counter
from datetime import UTC, date, datetime, time, timedelta

from job_agent.store.db import Store

PROBLEM = ("failed", "paused-blocked", "needs-answer")
DRY_RUNS = ("dry-run-filled", "dry-run-failed", "unsupported", "no-easy-apply")
REPLIES = ("interview", "rejected", "offer", "replied")


def _utc_bounds(day: date) -> tuple[str, str]:
    """The local day as [start, end) in the store's UTC ISO format."""
    start = datetime.combine(day, time.min).astimezone()  # local midnight, aware
    end = datetime.combine(day + timedelta(days=1), time.min).astimezone()
    return (
        start.astimezone(UTC).isoformat(timespec="seconds"),
        end.astimezone(UTC).isoformat(timespec="seconds"),
    )


def _local(at: str) -> str:
    return datetime.fromisoformat(at).astimezone().strftime("%H:%M")


def _line(r) -> str:
    return f"{r['title']} - {r['company']} ({r['location']}) {r['url']}"


def build(store: Store, day: date) -> str:
    since, until = _utc_bounds(day)
    rows = store.events(since, until)
    by_status: dict[str, list] = {}
    for r in rows:
        by_status.setdefault(r["status"], []).append(r)

    applied = by_status.get("applied", [])
    per_platform = Counter(r["platform"] for r in applied)
    out = [f"# Job Agent daily report - {day.isoformat()}", ""]
    out.append(f"New jobs found: {len(by_status.get('new', []))}")
    out.append(f"Queued: {len(by_status.get('queued', []))}  "
               f"Skipped by filters: {len(by_status.get('skipped', []))}")
    platforms = ", ".join(f"{p} {n}" for p, n in sorted(per_platform.items())) or "none"
    out.append(f"Applied: {len(applied)} ({platforms})")
    out.append("")

    out.append("## Applied")
    out += [f"- {_local(r['at'])} [{r['platform']}] {_line(r)}" for r in applied] or ["- none"]
    out.append("")
    out.append("## Dry runs (nothing submitted)")
    dry = [r for s in DRY_RUNS for r in by_status.get(s, [])]
    out += [
        f"- {r['status']}: [{r['platform']}] {_line(r)} - {r['reason'] or 'no reason logged'}"
        for r in dry
    ] or ["- none"]
    out.append("")
    out.append("## Failed, blocked or needs an answer")
    problems = [r for s in PROBLEM for r in by_status.get(s, [])]
    out += [
        f"- {r['status']}: [{r['platform']}] {_line(r)} - {r['reason'] or 'no reason logged'}"
        for r in problems
    ] or ["- none"]
    out.append("")
    out.append("## Replies")
    replies = [r for s in REPLIES for r in by_status.get(s, [])]
    out += [f"- {r['status']}: [{r['platform']}] {_line(r)}" for r in replies] or [
        "- none (reply tracker comes in phase 5)"
    ]
    out.append("")
    out.append("## New jobs")
    out += [f"- [{r['platform']}] {_line(r)}" for r in by_status.get("new", [])] or ["- none"]
    return "\n".join(out) + "\n"

