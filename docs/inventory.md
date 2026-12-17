# Inventory

Status: planned / in progress / done / broken / dropped.

| Feature | Status | Notes |
|---|---|---|
| Gmail read-only client | done | Signed in; token.json local |
| LinkedIn alert parser | done | 5 tests; Easy Apply flag |
| SQLite store | done | jobs + emails_read + status_log, dedupe |
| CLI fetch/status | done | real inbox: run 1 stored 79 jobs, run 2 added 0 |
| Filters + apply queue | done | `job-agent queue`; preferences.yaml (example committed); 79/79 queued with defaults |
| Daily report | done | `job-agent report [--date]`; saved to data/reports/<date>.md; replies wait for phase 5 |
| LinkedIn Easy Apply adapter | in progress | S5: 75 new jobs fetched, 17 dry runs: 6 reached the final step, 9 closed, 2 need user answers; 2026 radio layout (question in <p> before fieldset) handled; inline 'field is required' stops the run; D-6, D-7; real submit not built |
| Answers bank | done | `job-agent answers` (interactive / --set / --drafts / --review); per-company answers; drafts unapproved (D-8); refuses password/code questions |
| Antigravity drafting | done | `job-agent draft [--job]` (tailor.py): company research cached in data/companies/, drafts from data/profile.md; D-8 |
| Dry-run loop | done | workspace/dryrun_loop.sh [N]: apply, draft on needs-answer, retry once |
| Browser login | done | `job-agent login linkedin` (D-5) |
| Scheduler | planned | phase 4 |

