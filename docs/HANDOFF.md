# Handoff

Start here. Read this, docs/GOAL.md and the newest lead note in docs/handoffs/.

## Onboarding
- What it is: Reads Gmail for job openings (LinkedIn first, then Naukri and others), filters them broadly (quantity mode), and auto-applies one per hour per platform. Plan: docs/PLAN.md.
- How to run it: see CLAUDE.md, Commands.

## Architecture
- `src/job_agent/`: `config.py` (reads gitignored config.local.yaml), `gmail/client.py` (read-only OAuth, token.json), `parsers/linkedin.py` (alert email plain text -> Job), `store/db.py` (SQLite, dedupe on platform+job_id, `status_log` history, D-3), `models.py`, `filters.py` (preferences.yaml, D-4), `report.py` (daily report from status_log), `cli.py` (`fetch`, `status`, `queue`, `report`; run as `.venv/Scripts/python -m job_agent.cli <cmd>`).
- Planned next: Playwright LinkedIn Easy Apply (dry run first), answers bank, scheduler. See docs/PLAN.md.

## Gotchas
<!-- One line each, newest last: - thing that bites - what to do instead -->
- Reading saved email .txt with read_text() on Windows doubles line breaks - read bytes and decode.
- Google OAuth app is in Testing mode: sign-in expires every 7 days - publish needs homepage + privacy URLs on Branding page.
- Personal data (Gmail address, resume path) lives only in config.local.yaml; never commit it.
- heavy_lock.py cannot find a relative `.venv/Scripts/python` - pass the absolute path to python.exe.
- Status changes go through `Store.set_status` so the daily report sees them - never UPDATE jobs.status directly.

## Live session

Live session: Sprint 2 - CLI fetch, filters, daily report (2026-12-11 03:02)
