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
| LinkedIn Easy Apply adapter | in progress | dry runs: 1 filled 5/5 (S3); S4: 2 reached forms (needs answers), 5 closed postings; D-6, D-7; real submit not built |
| Answers bank | done | `job-agent answers` (interactive / --set); refuses password/code questions |
| Browser login | done | `job-agent login linkedin` (D-5) |
| Scheduler | planned | phase 4 |

