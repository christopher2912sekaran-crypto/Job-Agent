Title: Sprint 2 - CLI fetch/status and broad filters
# Sprint 1 lead note (2026-12-11)
## Needs user first
- Sign off docs/GOAL.md (still a template; run the goal-setting skill). docs/PLAN.md holds the agreed plan.
- User direction (2026-12-11): keep all work on `feature/phase-0-1-gmail`; the user merges to main later. Goal: a working automatic job applier. User re-approves Gmail sign-in every 7 days (OAuth stays in Testing). When token.json expires, re-run sign-in and tell the user.

## Done
- Method set up; plan agreed (D-1: quantity mode, auto-submit 1/hour/platform, no LLM).
- Gmail OAuth working (read-only, Desktop client, user is a test user); token.json local.
- LinkedIn alert parser on text/plain: 30/30 jobs from 5 real emails, Easy Apply flag (D-2).
- SQLite store with dedupe; 7 tests; ruff clean.

## In flight
- none

## Next
1. `cli.py` with `job-agent fetch` (search LinkedIn alerts, skip emails already read, store jobs) and `status`.
2. Run `fetch` on the real inbox twice: second run adds 0 jobs (phase 1 done criterion).
3. Phase 2: preferences.yaml filters (exclude keywords/companies only) and the apply queue.
4. New (user request): daily report - applied count per platform, list of jobs applied (title, company, link, time), failed / needs-answer jobs with reason, new jobs found, replies (interview/rejection) once the tracker exists. CLI `job-agent report` plus a saved file per day; add to docs/PLAN.md.
5. Then phase 3 (LinkedIn Easy Apply, dry run first) and phase 4 (hourly scheduler).

## Owed checks
- Phase 1 criterion "running twice stores each job once" on the real inbox: not run yet (CLI missing).

## Checks: pytest 7 passed, ruff clean, staged check PASS; commits 1d39750 (feature/phase-0-1-gmail), main at caf600c
## Metrics
Cost: 935k input-eq (~$2.89 list); peak context 140k; spend above 150k 0
Agents: none; errors: none
Typed messages 11; peer messages out 0; cache idle rewrites 0
review findings 0/0/0 | checks 1/0 | guard warnings 1/0
Goal progress: 0/0; GOAL.md still a template; next: sign off GOAL.md, phase 1 CLI
## Peers: none
