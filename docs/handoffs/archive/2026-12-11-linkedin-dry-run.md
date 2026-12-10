# Phase 3 LinkedIn Easy Apply dry run (worker)

Needs user: nothing. Dry run on job 4495462390 reached the final review step (5/5); nothing submitted.

## Done
- `src/job_agent/apply/linkedin.py`: `dry_run(page, job, answers, resume_path, shots_dir) -> Result`, `run(cfg, store, job_id, dry)`. Non-dry raises NotImplementedError. `safe_click` is the only click path and refuses text/aria-label containing "submit" (`guard_click`). Final step: screenshot, close via Dismiss/Escape, Discard.
- Store: `answers`, `questions` tables; `get_answers`, `set_answer`, `add_pending_question`, `pending_questions`, `log_event`, `normalize_question`.
- CLI: `apply --dry-run [--job ID]`, `answers [--set Q A]`.
- Tests: `tests/test_apply_store.py` (7). Full suite 18 passed; ruff clean.

## Runs (real LinkedIn: 2 of max 3)
1. failed: modal not found (`[role=dialog]`). LinkedIn's modal is a plain `<dialog>` element with hashed class names (SDUI).
2. filled: 5 steps (contact info, resume, additional questions, ..., review). Fields were all prefilled by LinkedIn; no pending questions.

## Key places
- `src/job_agent/apply/linkedin.py` COLLECT_JS (field collector, tags controls `data-ja`), `_fill_step`, `_close`, `_next_button`.
- Screenshots and modal HTML per step: `screenshots/2026-12-11/linkedin-4495462390-step{1..5}.png/.html` (gitignored; HTML holds personal data, kept out of workspace/ on purpose).
- Logs: `workspace/dryrun-1.log`, `workspace/dryrun-2.log`.

## Left / unverified
- Whether Discard actually removed the draft after the close was not visually confirmed (browser closed right after). Job status stays `queued`; `status_log` has `dry-run-filled`.
- Required-field logic is untested on real unanswered questions (needs-answer path, selects, checkboxes); only unit-tested pieces.
- Real submit intentionally absent.

## Fix round (no real runs)
Reviewer items 1-9, 11-13 fixed in `apply/linkedin.py` (pure helpers `decide_step`, `match_option`, `is_placeholder`, `classify_button`, `file_purpose`, `blocked_reason`, `pick_job`, `record`), `store/db.py` (`is_sensitive`, set_answer refuses, requeue on answers complete), `cli.py` (--dry-run required). Stale run-1 `dry-run-blocked` row deleted. Not re-verified on real LinkedIn: the rewritten selectors (`dialog[open]`, select placeholder check, file context). 31 tests pass.
