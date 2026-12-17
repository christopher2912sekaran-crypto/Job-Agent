"""job-agent command line: fetch, status, queue, report, login."""

from __future__ import annotations

import argparse
import sys
from datetime import date

from job_agent import config, filters, report
from job_agent.models import Job
from job_agent.parsers import linkedin
from job_agent.store.db import Store


def cmd_fetch(cfg: config.Config, store: Store, args: argparse.Namespace) -> int:
    from job_agent.gmail.client import Gmail  # Google libraries load only when needed

    gmail = Gmail(cfg)
    query = f"{linkedin.SENDER_QUERY} newer_than:{args.days}d"
    ids = gmail.search(query, limit=args.limit)
    emails = new_jobs = skipped = 0
    for msg_id in ids:
        if store.email_seen(msg_id):
            skipped += 1
            continue
        email = gmail.get(msg_id)
        jobs = linkedin.parse(email.text)
        added = sum(store.add_job(job, source_email=email.id) for job in jobs)
        store.mark_email(email.id, email.sender, email.subject, len(jobs))
        emails += 1
        new_jobs += added
        print(f"  {email.subject[:70]}: {len(jobs)} jobs, {added} new")
    print(f"fetch: {len(ids)} emails found, {emails} read, {skipped} already read, "
          f"{new_jobs} new jobs")
    return 0


def cmd_status(cfg: config.Config, store: Store, args: argparse.Namespace) -> int:
    counts = store.counts()
    if not counts:
        print("No jobs yet. Run: job-agent fetch")
        return 0
    for platform, by_status in sorted(counts.items()):
        parts = ", ".join(f"{s} {n}" for s, n in sorted(by_status.items()))
        print(f"{platform}: {sum(by_status.values())} jobs ({parts})")
    return 0


def _job(row) -> Job:
    return Job(row["platform"], row["job_id"], row["title"], row["company"], row["location"],
               row["url"], bool(row["easy_apply"]))


def cmd_queue(cfg: config.Config, store: Store, args: argparse.Namespace) -> int:
    prefs = filters.load(cfg.preferences_path)
    queued = skipped = 0
    for row in store.jobs(status="new", limit=100_000):
        reason = filters.check(_job(row), prefs)
        if reason:
            store.set_status(row["platform"], row["job_id"], "skipped", reason)
            skipped += 1
        else:
            store.set_status(row["platform"], row["job_id"], "queued")
            queued += 1
    print(f"queue: {queued} queued, {skipped} skipped by filters")
    rows = store.jobs(status="queued", limit=args.limit)
    for r in rows:
        flag = "EA" if r["easy_apply"] else "  "
        print(f"  {flag} [{r['platform']}] {r['title']} - {r['company']} ({r['location']})")
    return 0


def cmd_report(cfg: config.Config, store: Store, args: argparse.Namespace) -> int:
    day = date.fromisoformat(args.date) if args.date else date.today()
    text = report.build(store, day)
    cfg.reports_dir.mkdir(parents=True, exist_ok=True)
    path = cfg.reports_dir / f"{day.isoformat()}.md"
    path.write_text(text, encoding="utf-8")
    print(text)
    print(f"Saved: {path}")
    return 0


def cmd_login(cfg: config.Config, store: Store, args: argparse.Namespace) -> int:
    from job_agent import browser

    print(f"Opening Chrome (profile {cfg.browser_profile}). Sign in to {args.platform}, "
          "then close the window.")
    browser.open_for_login(cfg.browser_profile, args.platform)
    print("Window closed; the sign-in is saved in the profile.")
    return 0


def cmd_apply(cfg: config.Config, store: Store, args: argparse.Namespace) -> int:
    from job_agent.apply import linkedin as apply_linkedin

    return apply_linkedin.run(cfg, store, args.job, args.dry_run)


def cmd_draft(cfg: config.Config, store: Store, args: argparse.Namespace) -> int:
    from job_agent import tailor

    jobs = [r for r in store.jobs(status="needs-answer", limit=100_000)
            if not args.job or r["job_id"] == args.job]
    if not jobs:
        print("draft: no needs-answer job" + (f" {args.job}" if args.job else ""))
        return 1
    for j in jobs:
        print(f"\ndraft: {j['title']} - {j['company']} [{j['job_id']}]")
        try:
            saved = tailor.draft_job(store, cfg.root, dict(j))
        except (RuntimeError, OSError) as e:
            print(f"  failed: {e}")
            return 1
        for q, a, scope in saved:
            print(f"  [{scope}] {q}\n    -> {a}")
        left = store.conn.execute("SELECT COUNT(*) FROM questions WHERE job_id = ?",
                                  (j["job_id"],)).fetchone()[0]
        print(f"  drafted {len(saved)}, still open {left}")
    return 0


def _review(store: Store, interactive: bool) -> int:
    rows = store.drafts()
    if not rows:
        print("No drafts waiting for review.")
    for d in rows:
        where = d["company_key"] or "all companies"
        print(f"\n[{where}] {d['question']}\n  draft: {d['answer']}")
        if not interactive:
            continue
        c = input("  (a)pprove, (e)dit, (s)kip: ").strip().lower()
        if c == "a":
            store.approve(d["question_key"], d["company_key"])
        elif c == "e":
            new = input("  your answer: ").strip()
            if new:
                store.approve(d["question_key"], d["company_key"], new)
    return 0


def cmd_answers(cfg: config.Config, store: Store, args: argparse.Namespace) -> int:
    if args.drafts or args.review:
        return _review(store, args.review)
    if args.set:
        try:
            store.set_answer(args.set[0], args.set[1])
        except ValueError as e:
            print(e)
            return 1
        print(f"saved answer for: {args.set[0]}")
        return 0
    seen: set[str] = set()
    for q in store.pending_questions():
        if q["question_key"] in seen:
            continue
        seen.add(q["question_key"])
        print(f"\n{q['question']}  ({q['kind']})")
        if q["options"] and q["options"] != "[]":
            print(f"  options: {q['options']}")
        ans = input("  answer (blank to skip): ").strip()
        if ans:
            try:
                store.set_answer(q["question"], ans)
            except ValueError as e:
                print(f"  {e}")
    if not seen:
        print("No pending questions.")
    return 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="job-agent")
    sub = p.add_subparsers(dest="command", required=True)
    f = sub.add_parser("fetch", help="read new LinkedIn alert emails and store their jobs")
    f.add_argument("--days", type=int, default=7, help="look back this many days (default 7)")
    f.add_argument("--limit", type=int, default=200, help="most emails to look at")
    sub.add_parser("status", help="job counts per platform and status")
    q = sub.add_parser("queue", help="filter new jobs into the apply queue and list it")
    q.add_argument("--limit", type=int, default=50, help="most queued jobs to list")
    r = sub.add_parser("report", help="daily report; also saved to data/reports/<date>.md")
    r.add_argument("--date", help="YYYY-MM-DD, default today")
    lg = sub.add_parser("login", help="open the agent's Chrome profile to sign in by hand")
    lg.add_argument("platform", choices=["linkedin"])
    a = sub.add_parser("apply", help="Easy Apply dry run on one queued job (never submits)")
    a.add_argument("--dry-run", action="store_true", required=True,
                   help="fill the form, never submit (the only mode)")
    a.add_argument("--job", help="job id (default: first queued Easy Apply job)")
    an = sub.add_parser("answers", help="answer pending form questions")
    an.add_argument("--set", nargs=2, metavar=("QUESTION", "ANSWER"), help="save one answer")
    an.add_argument("--drafts", action="store_true", help="list drafted answers awaiting review")
    an.add_argument("--review", action="store_true",
                    help="approve or edit drafted answers (a real submit uses approved only)")
    d = sub.add_parser("draft", help="draft answers for needs-answer jobs with Antigravity")
    d.add_argument("--job", help="job id (default: every needs-answer job)")
    return p


COMMANDS = {"fetch": cmd_fetch, "status": cmd_status, "queue": cmd_queue, "report": cmd_report,
            "login": cmd_login, "apply": cmd_apply, "answers": cmd_answers, "draft": cmd_draft}


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):  # Windows consoles: never crash on an emoji subject
        sys.stdout.reconfigure(errors="replace")
    cfg = config.load()
    store = Store(cfg.db_path)
    try:
        return COMMANDS[args.command](cfg, store, args)
    finally:
        store.conn.close()


if __name__ == "__main__":
    sys.exit(main())
