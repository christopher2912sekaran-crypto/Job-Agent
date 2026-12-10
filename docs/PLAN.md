# Job Agent: plan

Status: draft, updated 2026-12-11. All questions answered.

## What it does

Job Agent reads your Gmail and finds job openings in it: job-alert emails, recruiter emails and saved-job digests. It keeps every job that passes a few broad filters and applies to them automatically, **one application per hour**. It also watches Gmail for replies, such as confirmations, interview invites and rejections, so every application has a current status.

Order of platforms: **LinkedIn**, then **Naukri**, then others (Indeed, Wellfound, and company career sites on Greenhouse, Lever or Workday).

## Decisions so far

| Topic | Decision |
|---|---|
| Gmail | One personal account. The address goes in local, gitignored config (`config.local.yaml`), never in the repo |
| Target roles | AI engineer and cloud engineer first in line, but open to all roles. This is a **quantity strategy**: broad filters, not careful picking |
| Submitting | **Auto-submit**, staggered to one application per hour per platform. Runs only during active hours (default 09:00–22:00), with random jitter |
| Claude | Not needed to run the agent. A Claude Pro subscription has no API access, and quantity mode doesn't need an LLM to score jobs. A cover note, where a form asks for one, comes from a template. Claude Code (this tool) is used to *build* the agent |
| Interface | CLI |
| Location | No constraint: any location, remote included. The location filter is off by default |
| Resume | One PDF on your machine. Its path is in `config.local.yaml` (gitignored). The resume is never copied into the repo |

## Risk you accepted

LinkedIn's and Naukri's terms ban automated activity. Auto-submitting can get the account restricted or banned. To lower that risk:

- Hourly pacing, active hours only, random delays between page actions.
- A daily cap per platform (default 12), and an off switch per platform.
- If a captcha, a sign-in check or an "unusual activity" page appears, that platform stops for the day and you get an alert. The agent never tries to get past these checks.
- A real browser profile that you sign into once, by hand. The agent never stores your passwords.
- **Dry-run mode** fills each form without clicking Submit. The first runs on every platform are dry runs, so you can check the filled forms before anything is sent.

## Architecture (Python)

```
Gmail API ──> ingest ──> parsers (per sender) ──> jobs DB (SQLite)
                                                     │
                               filters (preferences.yaml) ──> apply queue
                                                     │  scheduler: 1/hour/platform
                                apply adapters (Playwright): linkedin, naukri, greenhouse, lever, ...
                                                     │
Gmail API ──> reply tracker ──> status updates ──────┘
```

| Part | What it does | Notes |
|---|---|---|
| `gmail/` | OAuth sign-in, fetches new messages by query (for example `from:jobalerts-noreply@linkedin.com newer_than:2d`) | Read-only access (`gmail.readonly`). The sign-in token is stored locally and gitignored |
| `parsers/` | One parser per sender pulls title, company, location and job URL out of the email HTML | Saved real emails act as test fixtures |
| `store/` | SQLite tables: `jobs` (unique on platform + job id), `applications` (status history), `answers` (answers you've given to form questions) | Statuses: new → queued → applying → applied / needs-answer / failed / skipped → replied (interview / rejected / offer) |
| `profile/` | Resume PDF plus `preferences.yaml`: title keywords to include or exclude, locations, companies to skip | Quantity mode: anything not excluded goes to the queue |
| `scheduler/` | Takes the next queued job for each platform, one per hour within active hours. Applies the daily cap and the stop-on-captcha rule | Runs as a long-lived process or a Windows Task Scheduler job |
| `apply/` | One Playwright adapter per platform: open the job, fill the fields from `answers`, upload the resume, submit, then save a screenshot and log the result | A question with no saved answer marks the job `needs-answer` and the agent moves on. Once you answer it in the CLI, the answer is reused everywhere |
| `tracker/` | Matches Gmail replies to applications and updates their status | Daily summary in the CLI |
| `cli/` | `fetch`, `queue`, `run`, `pause <platform>`, `answers` (answer pending questions), `status`, `report`, `--dry-run` | |
| `report` | Daily report (user request 2026-12-11): applied count per platform; jobs applied (title, company, link, time); failed and needs-answer jobs with reason; new jobs found; replies (interview / rejection) once the tracker exists | `job-agent report`, also saved to `data/reports/<date>.md` |

Kept out of git: `credentials.json`, `token.json`, `.env`, `config.local.yaml`, the browser profile, the database and screenshots.

## Phases

| # | Delivers | Done when |
|---|---|---|
| 0 | Repo scaffold, venv, config loading, `.gitignore` for secrets, test setup | The tests run and secrets are ignored |
| 1 | Gmail sign-in, reading LinkedIn job-alert emails, parser, SQLite store, de-duplication | Running it twice on the real inbox stores each job exactly once |
| 2 | `preferences.yaml` filters, apply queue, CLI (`fetch`, `queue`, `status`) | `queue` lists the jobs that passed the filters |
| 3 | LinkedIn **Easy Apply** adapter plus the answers bank. Dry run first | One dry run fills a real form correctly. Then one real submit succeeds |
| 4 | Scheduler: hourly pacing, active hours, daily cap, stop-on-captcha | It runs unattended for a day, at most one submit per hour, every one logged |
| 5 | Reply tracker, daily summary | A confirmation or rejection email changes the job's status |
| 6 | Greenhouse and Lever adapters, for LinkedIn jobs that link out to a company site | Applies to a Greenhouse job end to end |
| 7 | Naukri: alert parser plus apply adapter | The same checks as phases 1 and 3, on Naukri |
| 8 | More platforms (Indeed, Wellfound, Workday) | Each platform is added on request |

Each phase is a separate branch and pull request into `main`.

## Safety rules for the code

- Only facts from your resume and the answers bank go into forms. A question with no answer is never guessed.
- Every submitted application is logged with a screenshot of the filled form.
- Gmail access is read-only.
- A captcha or security check stops that platform for the day. The agent never tries to get past these checks.

## Before phase 1 (setup you do once)

1. Create a Google Cloud project, turn on the Gmail API, and download an OAuth client file (`credentials.json`, desktop app type) into the repo folder. The file is gitignored. Step-by-step instructions will come with phase 1.
2. Check that LinkedIn job alerts are turned on and arriving in the Gmail account. Use broad searches, such as "AI engineer", "cloud engineer" and "software engineer", in your preferred locations.
