Title: Sprint 4 - Dry-run follow-ups and more LinkedIn dry runs
# Sprint 3 lead note (2026-12-11)
## Needs user first
- Check on LinkedIn that no draft application is left for Vanyar "Palantir Applied Engineer" (job 4495462390); Discard was not visually confirmed.
- First REAL submit: needs the user's explicit OK, after they look at a few more dry runs. Real submit is not built.
- Sign off docs/GOAL.md (still a template).
- Standing: stay on `feature/phase-0-1-gmail`; user merges. Gmail sign-in expires every 7 days.

## Done
- Playwright added (user approved), installed Chrome channel (D-5); `job-agent login linkedin`; user signed in (li_at present).
- Easy Apply DRY RUN (D-6): job 4495462390 filled through 5/5, screenshots in screenshots/2026-12-11/, nothing submitted. Answers bank + `job-agent answers`.
- Review (strongest model): 2 high + 6 med fixed in one round; re-review: safety rules hold. Worker note: docs/handoffs/archive/2026-12-11-linkedin-dry-run.md.

## In flight
- none

## Next (re-review leftovers, fix first, then dry runs)
1. MED report mapping: dry-run "failed" shows as a failed application; "skipped" (no Easy Apply) counts as "Skipped by filters"; "paused-blocked" missing from the report. Files: src/job_agent/apply/linkedin.py ~399-413, src/job_agent/report.py ~10,44.
2. MED false "blocked": full-body text check (linkedin.py ~21,110-113) matches job descriptions mentioning "captcha"/"unusual activity"; check only outside the job description (dialog + page chrome) or require a matching URL/element.
3. LOW batch: email-only "Sign in/Join" modal not seen as sign-in; required non-resume file upload loops needs-answer<->queued; `one[- ]time` in SENSITIVE too broad; "Preview" matches "review"; any checked radio counts as resume selected (~230); `--job` rows[0] ignores platform.
4. Then 2-3 more dry runs on different jobs (one per run), user checks screenshots; then ask for the first real submit.

## Owed checks
- Fixed selectors (dialog[open], placeholder logic) not yet run against real LinkedIn: the next dry run is their check.

## Checks: pytest 31 passed, ruff clean, staged check PASS; commits 064e797, 84e80a4, 29aa86f, see git log for this commit
## Metrics
Cost: 1042k input-eq (~$3.01 list); peak context 103k; spend above 150k 0
Agents: reviewer 1, worker 1; errors: nonzero exit 1
Typed messages 4; peer messages out 3; cache idle rewrites 0
review findings 13/13/12 then 6 new (2 med, 4 low) open | checks 2/0 | guard warnings 0/0
Goal progress: 0/0; GOAL.md still a template; phase 3 dry run done; next: real submit after user OK
## Peers: none
