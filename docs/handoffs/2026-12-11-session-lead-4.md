Title: Sprint 5 - Answers in, fresh dry runs, method review
# Sprint 4 lead note (2026-12-11)
## Needs user first
- Answer pending form questions: `job-agent answers` (10 open: a free-text "Summary" for Proximity Works 4498162006, and 9 "years of experience" questions for job 4495785680). Claude will not invent these.
- Check on LinkedIn that no draft application is left for Vanyar 4495462390 (from S3; Discard was not visually confirmed).
- First REAL submit: needs the user's explicit OK after looking at dry-run screenshots (screenshots/2026-12-11/). Real submit is not built.
- Sign off docs/GOAL.md (still a template).
- Standing: stay on `feature/phase-0-1-gmail`; user merges. Gmail sign-in expires every 7 days.

## Done
- S3 re-review leftovers fixed: dry-run statuses (dry-run-failed / no-easy-apply / unsupported), report "Dry runs" section, blocked-text ignores job description, sign-in modal blocks, the lows batch (D-7).
- Live dry run found a safety bug: a closed posting redirected to search, and the agent clicked an "Easy Apply" filter pill (no dialog opened, nothing filled). Fixed: act only on /jobs/view/<id>, only an "Easy Apply" button, close any non-Easy-Apply dialog. The strongest-model review also caught the external-Apply/"Continue" path; fixed and re-checked ("ship").
- Closed postings are now reported as such (closed_reason).
- 7 dry runs, nothing submitted: 2 reached real forms (resume picker check worked live) -> needs-answer; 5 closed postings.

## In flight
- none

## Next
1. If the user has answered: `job-agent apply --dry-run --job 4495785680` (and 4498162006); expect it to reach the final step.
2. `job-agent fetch` first: the stored 79 jobs are getting stale (no new alert emails at 03:40).
3. Sprint 5 = method review (every 5th sprint): `method-improve`, proposals only.
4. Low, open: is_easy_apply_dialog rejects any dialog mentioning "company website" (fails safe); BODY_TEXT_JS uses textContent (hidden text may give a false blocked; fails safe).

## Owed checks
- The non-Easy-Apply dialog check and Discard scoping have not met a real external-Apply job yet.

## Checks: pytest 39 passed, ruff clean, staged check PASS; commits b7d2bf5, see git log for the docs commit
## Metrics
Cost: 979k input-eq (~$3.04 list); peak context 116k; spend above 150k 0
Agents: reviewer 1; errors: none
Typed messages 0; peer messages out 3; cache idle rewrites 0
review findings 12/12/12 (1 high, 2 med, 9 low) | checks 2/0 | guard warnings 0/0
Goal progress: 0/0; GOAL.md still a template; next: real submit after user answers + OK
## Peers: none
