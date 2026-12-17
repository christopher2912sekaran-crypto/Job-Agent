# Handoff

Start here. Read this, docs/GOAL.md and the newest lead note in docs/handoffs/.

## Onboarding
- What it is: Reads Gmail for job openings (LinkedIn first, then Naukri and others), filters them broadly (quantity mode), and auto-applies one per hour per platform. Plan: docs/PLAN.md.
- How to run it: see CLAUDE.md, Commands.

## Architecture
- `src/job_agent/`: `config.py` (reads gitignored config.local.yaml), `gmail/client.py` (read-only OAuth, token.json), `parsers/linkedin.py` (alert email plain text -> Job), `store/db.py` (SQLite, dedupe on platform+job_id, `status_log` history, D-3), `models.py`, `filters.py` (preferences.yaml, D-4), `report.py` (daily report from status_log), `browser.py` (Chrome profile, D-5), `apply/linkedin.py` (Easy Apply dry run, D-6), `cli.py` (`fetch`, `status`, `queue`, `report`, `login`, `apply --dry-run`, `answers`; run as `.venv/Scripts/python -m job_agent.cli <cmd>`).
- Planned next: report status mapping for dry runs, more dry runs, then the first real submit (user OK), scheduler. See docs/PLAN.md.

## Gotchas
<!-- One line each, newest last: - thing that bites - what to do instead -->
- Reading saved email .txt with read_text() on Windows doubles line breaks - read bytes and decode.
- Google OAuth app is in Testing mode: sign-in expires every 7 days - publish needs homepage + privacy URLs on Branding page.
- Personal data (Gmail address, resume path) lives only in config.local.yaml; never commit it.
- heavy_lock.py cannot find a relative `.venv/Scripts/python` - pass the absolute path to python.exe.
- LinkedIn's Easy Apply modal is a plain `<dialog open>`, not `[role=dialog]`; select placeholders are `<option value="" disabled hidden>`.
- Dry-run screenshots and saved modal HTML hold personal data - keep them in screenshots/ (gitignored), never workspace/.
- Status changes go through `Store.set_status` so the daily report sees them - never UPDATE jobs.status directly.
- Alert-email jobs go stale fast (5 of 7 S4 dry runs hit closed postings) - fetch fresh alerts before a dry-run batch; closed pages may redirect to search (D-7).
- `agy -p` in plan mode refuses shell commands headless; tell it to use only search_web/read_url, never --dangerously-skip-permissions (D-8). --json-schema is not enforced in print mode: ask for a JSON block and parse it.
- LinkedIn's 2026 Easy Apply radios: question is a <p> before the fieldset, option text in [role=radio], empty <label>; required shows only as a trailing '*'.

## Live session

Live session: Sprint 5 - Antigravity drafting and dry-run loop (2026-12-17, ended)
