# Decisions

Grep by id (`grep -n "^## D-12" docs/decisions.md`) or keyword; never read whole. Next id: one more than the highest `## D-` in this file. Entries are added by the `spec-keeper` skill.

Format:

    ## D-n (YYYY-MM-DD) Short title
    Decision: what we do.
    Rejected: other options, one line each.
    Why: the reason, with the number or incident behind it.

## D-1 (2026-12-11) Quantity mode, auto-submit, no LLM dependency
Decision: Broad filters, auto-submit one application per hour per platform in active hours, daily cap, stop on captcha; no Claude API.
Rejected: assisted (stop-before-Submit) default; LLM scoring.
Why: user chose quantity and auto-submit; Claude Pro has no API access.

## D-2 (2026-12-11) Parse LinkedIn alerts from the plain-text part
Decision: parse text/plain (cards split by dashed lines; title/company/location before `View job:`).
Rejected: HTML parsing.
Why: 30/30 jobs parsed correctly from 5 real alerts; HTML is ~95 KB of tables.


## D-3 (2026-12-11) Status history table drives queue and report (autonomous)
Decision: every status change is a row in `status_log` (platform, job_id, status, reason, UTC time); the daily report is built from it by local day.
Rejected: a separate `applications` table now; report from `jobs.first_seen` only.
Why: the report needs per-day applied/failed/needs-answer with reasons and times; one log covers all statuses, phases 3-5 just call `set_status`.

## D-4 (2026-12-11) Filters are substring/exact, all off by default (autonomous)
Decision: `preferences.yaml` (gitignored, example committed): exclude title keywords (substring), exclude companies (exact), optional include keywords and locations; empty = pass all.
Rejected: scoring or regex rules.
Why: quantity mode (D-1); with defaults 79/79 real jobs queue.

## D-5 (2026-12-11) Playwright drives the installed Chrome
Decision: dependency `playwright` (1.65.3, user approved); launch with `channel="chrome"` and a persistent profile in `browser-profile/` the user signs into by hand.
Rejected: Playwright's bundled Chromium (extra download, looks less like a real browser); Selenium.
Why: Chrome 158 already installed and launches headless from the venv; a real profile lowers the risk flagged in PLAN.md.

## D-6 (2026-12-11) Easy Apply is dry-run only, guarded clicks, never guess
Decision: `apply/linkedin.py` has no submit mode (non-dry-run raises); every click goes through `safe_click`, which refuses "submit" text/aria-label; at the Submit step it screenshots, closes and discards. Answers only from the answers bank or LinkedIn prefill, exact option match only; required unanswered -> needs-answer. Resume uploads only to resume/CV inputs. Password inputs, /login|/checkpoint|/authwall|/uas/ URLs, captcha text -> paused-blocked; password/code questions are never stored.
Rejected: substring option matching (picked "JavaScript" for "Java"); uploading the resume to any file input.
Why: first real dry run (job 4495462390) reached step 5/5 with nothing sent; strongest-model review found 2 high issues (cover-letter upload, password stored as an answer), fixed and re-reviewed.

## D-7 (2026-12-11) Dry runs act only on the job's own page and the Easy Apply modal (autonomous)
Decision: `dry_run` proceeds only when the URL is `linkedin.com/(comm/)jobs/view/(slug-)<id>` (`on_job_page`), clicks only a button that says Easy Apply (`button.jobs-apply-button:has-text("Easy Apply")` or `aria-label^="Easy Apply to"`), and closes any dialog that is not "Apply to <company>" as `unsupported`. Dry-run outcomes have their own statuses: dry-run-failed (retryable with `--job`), no-easy-apply (incl. closed postings), unsupported (non-resume upload, external apply), paused-blocked; the report lists them under "Dry runs". Blocked-text matching ignores the job description.
Rejected: `currentJobId` search pages (redirects keep it and show an "Easy Apply" filter pill); a bare `button.jobs-apply-button` (also the external Apply, whose "Continue" shares the profile).
Why: a live dry run on a closed posting redirected to search and clicked the filter pill; the strongest-model re-review found the external-Apply path. Both fixed and re-checked (commit b7d2bf5).

## D-8 (2026-12-17) Antigravity drafts answers per company; drafts need approval before a real submit (user)
Decision: `job-agent draft` (src/job_agent/tailor.py) calls the Antigravity CLI `agy -p --mode plan` in data/agy-work/, told to use only search_web/read_url. One research call per company, cached in data/companies/<slug>.md; one draft call per job from data/profile.md (resume, phone/email stripped), the saved job description (data/jobs/), the research and the user's own answers. The user chose that factual questions (years, notice, visa) are drafted too. Drafts: source 'drafted', approved 0; free-text answers are per company (`company_answers`), facts general (`answers`, new columns source/approved; old rows = user, approved). Dry runs use drafts; `get_answers(approved_only=True)` is for the future real submit; `answers --review` approves or edits. A draft never replaces a user answer; drafts with a phone/email, "unknown", a non-option answer or a password/code question are dropped. Supersedes D-1's "no LLM dependency" for answers only.
Rejected: `--dangerously-skip-permissions` (agy tried a shell command for research); drafts counting as approved; one answer per question for every company.
Why: user asked for company-tailored answers and a growing answers bank (2026-12-17); real submits must not send AI text the user has not seen.
