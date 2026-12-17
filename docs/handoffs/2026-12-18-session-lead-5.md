Title: Sprint 6 - Dry-run batches, review drafts, method review
# Sprint 5 lead note (2026-12-18)
## Needs user first
- Answer the 3 open questions: current annual CTC and notice period in days (Adept Global 4498366157), and willingness to undergo a background check (Inntally 4499192885). Use `job-agent answers`, or add CTC and notice period to data/profile.md so drafts can cover differently worded versions.
- Review the drafts: `job-agent answers --review` (Proximity Works Summary; years of Deterministic LLM Programming = 2; GCP = 0). A real submit uses approved answers only (D-8).
- Optional: paste anything from your LinkedIn profile that is not on the resume into data/profile.md (the profile URL needs sign-in, so drafts use the resume only).
- Still open from S4: Vanyar 4495462390 draft check; sign off docs/GOAL.md; the first real submit needs your explicit OK, and real submit is not built.
- Standing: stay on `feature/phase-0-1-gmail`; user merges. Gmail sign-in expires every 7 days.

## Done
- Antigravity drafting (D-8): `job-agent draft [--job]` in src/job_agent/tailor.py runs `agy -p --mode plan`, told to use search_web/read_url only. Company research is cached in data/companies/. Drafts come from data/profile.md (the resume, phone and email stripped), the job description (now saved by the dry run to data/jobs/), the research and the user's own answers.
- Answers bank: new `company_answers` table plus source/approved columns on `answers` (migration in Store.__init__; DB backed up to data/job_agent.backup-2026-12-17.db). `answers --drafts` and `--review`; a draft never replaces a user answer.
- The user's 9 years-of-experience answers saved. Job 4495785680 has closed.
- 75 new jobs fetched. 17 dry runs: 6 reached the final step and closed without submitting (Jobgether x3, Kake, Anblicks, Trigent), 9 closed postings, 1 with no Easy Apply button, 2 needs-answer.
- Fixes: the 2026 radio layout (question is a <p> before the fieldset, option text in [role=radio]); a trailing '*' counts as required; inline "This field is required" after Next stops the run instead of looping 12 steps.
- Loop: workspace/dryrun_loop.sh [N] (gitignored, local only): apply, draft on needs-answer, retry once.

## In flight
- none

## Next
1. `job-agent fetch`, then `sh workspace/dryrun_loop.sh 8` in the background, batch after batch; after each batch, spot-check new drafts against data/profile.md.
2. Sprint 5 method review was not run (context guard). Run `method-improve` now, proposals only.
3. Consider filling optional fields that have a known answer (e.g. current location = Pune) before a real submit.
4. Low: the loop script is gitignored; move it into the CLI (`apply --dry-run --count N --draft`) if it is kept.

## Owed checks
- The radio-layout fix has been seen live on one job (Inntally); checkbox groups in the new layout have not.
- The non-Easy-Apply dialog check and Discard scoping still have not met a real external-Apply job.

## Checks: pytest 48 passed, ruff clean; commits: see git log (Sprint 5 commit)
## Metrics
Cost: 963k input-eq (~$2.94 list); peak context 129k; spend above 150k 0
Agents: none; errors: cwd drift 1
Typed messages 4; peer messages out 0; cache idle rewrites 0
review findings 0/0/0 (no feature-review run: lead-only change; owed for D-8 before real submit) | checks 1/0 | guard warnings 1/0
Goal progress: 0/0; GOAL.md still a template; next: real submit after the user approves drafts and gives an OK
## Peers: none
