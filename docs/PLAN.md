# Job Agent: plan

Status: draft, 2026-12-11. Waiting on the open questions at the end.

## What it does

Job Agent reads your Gmail and finds job openings in it: job-alert emails, recruiter emails and saved-job digests. It checks each job against your profile and puts the good matches in a queue. It applies to the ones you approve. It also watches Gmail for replies, such as confirmations, interview invites and rejections, so every application has a current status.

Order of platforms: **LinkedIn**, then **Naukri**, then others (Indeed, Wellfound, and company career sites on Greenhouse, Lever or Workday).

## Risk to settle first: platform terms

LinkedIn's User Agreement and Naukri's terms ban bots and automated activity on their sites. Accounts caught auto-applying get restricted or banned. This shapes the design:

- **Default: assisted apply.** The agent fills the form and stops before Submit. You review it and click Submit yourself, or confirm in one keypress. This keeps you in control and is much harder to flag than unattended runs.
- **Optional, at your own risk: auto-submit.** This would be per platform, off by default, with a low daily cap and human-like pacing. You decide whether to switch it on (see Questions).
- **External company forms** (Greenhouse, Lever, Workday) don't carry the same account risk, and many LinkedIn and Naukri jobs link out to them. These are the safest place for full automation.
- The agent never stores your platform passwords. It uses a browser profile that you sign into once, by hand.

## Architecture (Python)

```
Gmail API ──> ingest ──> parsers (per sender) ──> jobs DB (SQLite)
                                                     │
                       profile + resume ──> scorer (Claude API)
                                                     │
                                         review queue (CLI first, web later)
                                                     │ approved
                                apply adapters (Playwright): linkedin, naukri, greenhouse, lever, ...
                                                     │
Gmail API ──> reply tracker ──> status updates ──────┘
```

| Part | What it does | Notes |
|---|---|---|
| `gmail/` | OAuth sign-in, fetches new messages by query (for example `from:jobalerts-noreply@linkedin.com newer_than:2d`) | Starts with the `gmail.readonly` scope. Token kept locally and gitignored |
| `parsers/` | One parser per sender pulls title, company, location and job URL out of the email HTML. Recruiter emails go to the LLM extractor | Saved real emails act as test fixtures |
| `store/` | SQLite tables: `jobs` (unique on platform + job id), `applications` (status history), `answers` (reusable form answers) | Statuses: new → scored → approved/skipped → applying → applied → replied (interview/rejected/offer) |
| `profile/` | Your resume plus `preferences.yaml`: roles, locations, remote, minimum pay, notice period, companies or keywords to skip | The single source of truth for what the agent says about you |
| `scorer/` | Hard filters first (location, keywords), then Claude scores fit from 0 to 100 with reasons and drafts a cover note | Never invents experience. Only uses what's in the profile |
| `review/` | CLI: list matches, show the reason, approve or skip, edit the cover note | A small local web UI later, if wanted |
| `apply/` | One Playwright adapter per platform: open the job, fill the fields from the profile and `answers`, upload the resume, then stop before Submit (or submit, if auto is on) | Unknown questions pause the job and ask you. Your answer is saved for next time |
| `tracker/` | Matches Gmail replies to applications (by company or thread) and updates their status | Daily summary of new matches, applications and replies |

Secrets (`credentials.json`, `token.json`, `.env` with the Claude API key, the browser profile folder) all stay out of git.

## Phases

| # | Delivers | Done when |
|---|---|---|
| 0 | Repo scaffold, venv, config loading, `.gitignore` for secrets, test setup | The tests run and secrets are ignored |
| 1 | Gmail sign-in, reading LinkedIn job-alert emails, parser, SQLite store, de-duplication | Running it twice on a real inbox stores each job exactly once |
| 2 | Profile, scorer, CLI review queue | You see ranked matches with reasons and can approve or skip them |
| 3 | LinkedIn **Easy Apply**, assisted mode | One real approved job is filled and stopped at Submit, with nothing invented in it |
| 4 | Reply tracker, daily summary | A confirmation or rejection email changes the job's status |
| 5 | External ATS adapters (Greenhouse, Lever) for jobs that link out | Applies to a Greenhouse job end to end |
| 6 | Naukri: alert parser plus apply adapter | The same checks as phases 1 and 3, on Naukri |
| 7 | More platforms (Indeed, Wellfound, Workday) and an optional web UI | Each platform is added on request |

Each phase is a separate branch and pull request into `main`.

## Safety rules for the code

- Nothing gets submitted without your approval unless auto-submit is on for that platform.
- Daily cap on applications per platform, with random delays between actions.
- Only facts from the profile go into forms. If a field has no known answer, the job pauses and asks you.
- Every submitted application is logged with a screenshot of the filled form.
- Gmail access is read-only until a phase actually needs more.

## Questions for you

1. Which Gmail account, and are the LinkedIn job alerts already arriving there? (Alerts are the cheapest source of jobs.)
2. Target roles, locations, remote or on-site, and minimum pay?
3. Assisted apply only, or do you want auto-submit as an option on LinkedIn and Naukri, knowing the ban risk?
4. Do you have a Claude API key for the scorer and cover notes?
5. Is a CLI review queue fine to start, or do you want a web page from the beginning?
