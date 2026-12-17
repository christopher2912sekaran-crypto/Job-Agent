"""Draft answers to pending form questions with the Antigravity CLI (`agy`), per company (D-8).

- Company research: one `agy` call per company (search_web only), cached in data/companies/.
- Drafts: one `agy` call per job, from data/profile.md (no phone/email), the research, the
  job description (saved by the dry run) and the user's own answers. Saved as source
  'drafted', approved = 0: dry runs use them, a real submit needs `job-agent answers --review`.
- `agy` runs in plan mode in data/agy-work/, told to use only search_web / read_url.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

from job_agent.store.db import Store, company_key, is_sensitive, normalize_question

TOOLS_RULE = ("Use only your search_web and read_url tools. Never run shell commands, never"
              " create or edit files.")
CONTACT = re.compile(r"\+?\d[\d\s-]{8,}\d|[\w.+-]+@[\w-]+\.[\w.]+")
MAX_DESC = 6000
MAX_RESEARCH = 5000


def slug(company: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", company_key(company)).strip("-") or "unknown"


def agy(prompt: str, workdir: Path, timeout_s: int = 300) -> str:
    """Run one print-mode prompt; return the response text ('' on failure)."""
    exe = shutil.which("agy")
    if exe is None:
        raise RuntimeError("Antigravity CLI `agy` not found on PATH")
    workdir.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [exe, "-p", prompt, "--output-format", "json", "--mode", "plan",
         "--print-timeout", f"{timeout_s}s"],
        cwd=workdir, capture_output=True, text=True, encoding="utf-8",
        timeout=timeout_s + 60, check=False)  # a failed call returns '' below
    for line in reversed(proc.stdout.strip().splitlines()):
        if line.startswith("{"):
            try:
                return json.loads(line).get("response", "") or ""
            except json.JSONDecodeError:
                break
    return ""


def research(company: str, root: Path, refresh: bool = False) -> str:
    """Company notes, cached per company."""
    path = root / "data" / "companies" / f"{slug(company)}.md"
    if path.exists() and not refresh:
        return path.read_text(encoding="utf-8")
    prompt = (f"{TOOLS_RULE}\nResearch the company '{company}' for a job applicant. In under"
              " 400 words of markdown give: what it does and for whom; main products or"
              " platforms; tech stack and engineering culture if known; recent news (last 12"
              " months); stated values or mission. Say 'unknown' rather than guess. If it is"
              " a staffing or job-aggregator firm posting for a client, say so.")
    text = agy(prompt, root / "data" / "agy-work").strip()
    if text:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"# {company}\n\n{text}\n", encoding="utf-8")
    return text


def _json_block(text: str):
    m = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL) or re.search(r"(\{.*\})",
                                                                            text, re.DOTALL)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except json.JSONDecodeError:
        return None


def check_draft(q: dict, answer: str) -> str | None:
    """Return the answer to save, or None if it must not be saved."""
    a = (answer or "").strip()
    if not a or a.lower() in ("unknown", "n/a", "skip") or is_sensitive(q["question"]):
        return None
    if CONTACT.search(a):
        return None  # phone/email never come from a draft
    opts = q.get("options") or []
    if opts:
        hit = [o for o in opts if o.strip().lower() == a.lower()]
        return hit[0] if hit else None
    if q.get("kind") in ("number",) or re.search(r"\bhow many years\b", q["question"], re.IGNORECASE):
        n = re.search(r"\d+(?:\.\d+)?", a)
        return n.group(0) if n else None
    return a


def build_prompt(job: dict, questions: list[dict], profile: str, notes: str, desc: str,
                 known: dict[str, str]) -> str:
    qs = [{"question": q["question"], "kind": q["kind"], "options": q["options"]}
          for q in questions]
    return (
        f"{TOOLS_RULE} You do not need any tool for this task.\n"
        "You fill in a job application form for the candidate below. Answer each question"
        " truthfully from the candidate profile and the candidate's own answers; never invent"
        " employers, titles, numbers, certifications or achievements. Free-text answers: first"
        " person, specific to this company and role (use the company notes and the job"
        " description), under 120 words, no greeting or sign-off, no phone or email."
        " Questions with options: answer with one option's exact text. 'How many years'"
        " questions: always a whole number. Use the candidate's own answer for a matching"
        " skill; otherwise estimate from the dates of the profile roles where that skill or a"
        " close one was used (round down), and 0 if the profile shows no related work. Other"
        " facts the profile does not state (salary, CTC, notice period, visa): give"
        " \"unknown\".\n"
        "Scope: 'company' for answers tailored to this company (why us, summary, cover"
        " note), 'general' for facts true for every application.\n"
        'Reply with only a JSON block: {"answers": [{"question": "<exact question>",'
        ' "answer": "...", "scope": "company|general"}]}\n\n'
        f"## Job\n{job['title']} at {job['company']} ({job['location']})\n\n"
        f"## Job description\n{desc[:MAX_DESC] or 'not saved'}\n\n"
        f"## Company notes\n{notes[:MAX_RESEARCH] or 'none'}\n\n"
        f"## Candidate profile\n{profile}\n\n"
        f"## Candidate's own answers\n{json.dumps(known, indent=0)}\n\n"
        f"## Questions\n{json.dumps(qs, indent=1)}\n")


def draft_job(store: Store, root: Path, job: dict) -> list[tuple[str, str, str]]:
    """Draft answers for one job's pending questions; return (question, answer, scope)."""
    rows = list(store.conn.execute(
        "SELECT question, kind, options FROM questions WHERE platform = ? AND job_id = ?",
        (job["platform"], job["job_id"])))
    questions = [{"question": r["question"], "kind": r["kind"] or "text",
                  "options": json.loads(r["options"] or "[]")} for r in rows
                 if not is_sensitive(r["question"])]
    if not questions:
        return []
    profile_path = root / "data" / "profile.md"
    if not profile_path.exists():
        raise RuntimeError(f"missing {profile_path}: the candidate profile for drafts")
    profile = CONTACT.sub("[removed]", profile_path.read_text(encoding="utf-8"))
    desc_path = root / "data" / "jobs" / f"{job['platform']}-{job['job_id']}.txt"
    desc = desc_path.read_text(encoding="utf-8") if desc_path.exists() else ""
    notes = research(job["company"], root)
    known = {r["question"]: r["answer"] for r in store.conn.execute(
        "SELECT question, answer FROM answers WHERE source = 'user'")}
    reply = agy(build_prompt(job, questions, profile, notes, desc, known),
                root / "data" / "agy-work")
    (root / "data" / "agy-work" / "last-draft-reply.txt").write_text(reply, encoding="utf-8")
    data = _json_block(reply) or {}
    by_key = {normalize_question(q["question"]): q for q in questions}
    saved = []
    for item in data.get("answers", []):
        q = by_key.get(normalize_question(str(item.get("question", ""))))
        if q is None:
            continue
        ans = check_draft(q, str(item.get("answer", "")))
        if ans is None:
            continue
        scope = "company" if (item.get("scope") == "company"
                              or q["kind"] == "textarea") else "general"
        if store.set_answer(q["question"], ans, source="drafted",
                            company=job["company"] if scope == "company" else None):
            saved.append((q["question"], ans, scope))
    return saved
