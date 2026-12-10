Title: Sprint 3 - LinkedIn Easy Apply dry run
# Sprint 2 lead note (2026-12-11)
## Needs user first
- Sign off docs/GOAL.md (still a template; run the goal-setting skill). docs/PLAN.md holds the agreed plan.
- Phase 3 needs, before any real submit (Playwright approved and installed 2026-12-11, D-5): the user's OK for the first real submit after the dry run is checked. Dry runs need no OK.
- Optional: copy preferences.example.yaml to preferences.yaml and add excludes (default queues everything, 79/79).
- Standing direction: stay on `feature/phase-0-1-gmail`; the user merges. Gmail sign-in expires every 7 days: re-run and tell the user.

## Done
- LinkedIn signed in by hand via `job-agent login linkedin` (browser-profile/, li_at cookie present, checked locally).
- `job-agent fetch` / `status` / `queue` / `report` (src/job_agent/cli.py; run `.venv/Scripts/python -m job_agent.cli <cmd>`).
- Phase 1 criterion met on the real inbox: run 1 read 14 emails, stored 79 jobs; run 2 read 0, added 0.
- Phase 2: filters.py + preferences.yaml (D-4); queue moved 79 new -> queued, 0 skipped.
- Daily report (user request): report.py from new `status_log` table (D-3); saved to data/reports/<date>.md; added to PLAN.md.
- stdout set to errors=replace so emoji subjects cannot crash the Windows console.

## In flight
- none

## Next
1. Phase 3: Playwright LinkedIn Easy Apply adapter, DRY RUN ONLY (fill, never click Submit), screenshot each filled form; `answers` table + `job-agent answers`; unanswered question -> `needs-answer` with reason via `Store.set_status`.
2. Playwright is installed (user approved). Use installed Chrome: `chromium.launch_persistent_context(<profile dir>, channel="chrome")`; profile dir `browser-profile/` (gitignored). No `playwright install` download needed.
3. Phase 4 scheduler after a dry run is checked by the user.

## Owed checks
- none (phase 1 and 2 criteria run this session)

## Checks: pytest 11 passed, ruff clean; commits see below
## Metrics
Cost: 230k input-eq (~$0.85 list); peak context 69k; spend above 150k 0
Agents: none; errors: none
Typed messages 0; peer messages out 1; cache idle rewrites 0
review findings 0/0/0 (no reviewer spawned: small single-owner change, no auth/regex/submit) | checks 1/0 | guard warnings 0/0
Goal progress: 0/0; GOAL.md still a template; phases 1-2 done per PLAN.md; next: phase 3 dry run
## Peers: none
