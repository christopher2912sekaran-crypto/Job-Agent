"""LinkedIn Easy Apply, DRY RUN ONLY.

Fills the form through to the final review step, screenshots every step, then closes the modal
and discards. There is deliberately no submit mode: every click goes through `safe_click`, which
refuses anything whose text or aria-label contains "submit".
"""

from __future__ import annotations

import random
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

from job_agent.models import Job
from job_agent.store.db import is_sensitive, normalize_question

MAX_STEPS = 12
BLOCK_URL_PARTS = ("/checkpoint", "/authwall", "/login", "/uas/", "captcha")
BLOCK_TEXT_PARTS = ("security verification", "verify you're a human", "unusual activity",
                    "let's do a quick security check", "captcha")
NEXT_RE = re.compile(r"\b(next|continue|review)\b")  # whole words: "Preview" is not "Review"


class ClickRefused(Exception):
    """Raised when a click target looks like Submit."""


@dataclass
class Result:
    outcome: str  # filled | needs-answer | blocked | failed | no-easy-apply | unsupported
    reason: str = ""
    screenshots: list[str] = field(default_factory=list)
    questions: list[dict] = field(default_factory=list)  # {question, kind, options}


def guard_click(*texts: str | None) -> None:
    """Raise ClickRefused if any text mentions submit."""
    for t in texts:
        if t and "submit" in t.lower():
            raise ClickRefused(f"refusing to click: {t.strip()[:80]!r}")


def safe_click(locator) -> None:
    """The only way this module clicks inside the apply flow."""
    text = locator.inner_text(timeout=5000) or ""
    aria = locator.get_attribute("aria-label") or ""
    guard_click(text, aria)
    locator.click(timeout=8000)


def pause() -> None:
    time.sleep(random.uniform(1, 3))


def _clean_label(text: str) -> str:
    """LinkedIn repeats labels (visible + hidden span); collapse 'X X' to 'X' (exact halves)."""
    t = " ".join(text.split())
    half = len(t) // 2
    if len(t) % 2 == 1 and t[half] == " " and t[:half] == t[half + 1:]:
        return t[:half]
    return t


# Pure decision helpers (unit-tested without a browser).

def is_placeholder(label: str, value: str, disabled: bool = False) -> bool:
    """True if a select's selected option is a placeholder rather than a real choice."""
    lab = " ".join((label or "").lower().split())
    return (not (value or "").strip() or disabled
            or lab in ("", "select an option", "select", "please select", "choose")
            or lab.startswith(("select an option", "please select")))


def match_option(options: list[dict], answer: str) -> dict | None:
    """Exact (case/whitespace-insensitive) option match; never a substring guess."""
    a = " ".join(answer.lower().split())
    for o in options:
        if " ".join(o["label"].lower().split()) == a:
            return o
    return None


def classify_button(text: str | None, aria: str | None = None) -> str:
    """'submit' | 'next' | 'other' for a modal footer button."""
    t = f"{text or ''} {aria or ''}".lower()
    if "submit" in t:
        return "submit"
    if "dismiss" in t or "back" in t.split():
        return "other"
    return "next" if NEXT_RE.search(t) else "other"


def file_purpose(context: str) -> str:
    """'resume' | 'other' from the text around a file input (cover letter is never a resume)."""
    c = context.lower()
    if "cover letter" in c:
        return "other"
    return "resume" if re.search(r"\bresume\b|\bcv\b|curriculum", c) else "other"


CLOSED_TEXT_PARTS = ("unable to load the page", "job posting has been removed",
                     "no longer accepting applications")


def on_job_page(url: str, job_id: str) -> bool:
    """True only on this job's own page; a closed posting often redirects to a search list."""
    return bool(re.match(rf"https://(?:[a-z]+\.)?linkedin\.com/(?:comm/)?jobs/view/"
                         rf"(?:[^/?#]*-)?{re.escape(job_id)}(?:[/?#]|$)", url))


def is_easy_apply_dialog(text: str) -> bool:
    """The Easy Apply modal ("Apply to <company>"), not the external-apply / share-profile one."""
    t = " ".join(text.lower().split())
    return "apply to " in t and not any(
        w in t for w in ("share your profile", "continue to apply", "external site", "company website"))


def closed_reason(body_text: str) -> str | None:
    """Why a job page has no Easy Apply because the posting is gone or closed."""
    t = body_text.lower()
    for p in CLOSED_TEXT_PARTS:
        if p in t:
            return f"posting closed or removed: page says {p!r}"
    return None


def blocked_reason(url: str, body_text: str, dialog_text: str = "",
                   has_password: bool = False,  # staged-check: ok
                   has_login: bool = False) -> str | None:
    """body_text must already exclude the job description (BODY_TEXT_JS does that)."""
    u = url.lower()
    if any(p in u for p in BLOCK_URL_PARTS):
        return f"blocked page: {url}"
    if has_password:
        return "blocked: password field on page"
    if has_login:
        return "blocked: sign-in prompt on page (not signed in?)"
    text = f"{body_text}\n{dialog_text}".lower()
    for p in BLOCK_TEXT_PARTS:
        if p in text:
            return f"blocked: page mentions {p!r}"
    return None


def decide_step(fields: list[dict], answers: dict[str, str], resume_selected: bool,
                resume_path: Path | None) -> tuple[list[dict], list[dict]]:
    """Return (actions, missing questions). Actions: upload / fill / select / click."""
    actions: list[dict] = []
    missing: list[dict] = []
    for f in fields:
        label = _clean_label(f["label"] or "")
        kind = f["kind"]
        opts = [o["label"] for o in f["options"]]

        def need(q=label, k=kind, o=opts):
            missing.append({"question": q, "kind": k, "options": o})

        if kind == "file":
            if file_purpose(f.get("context", "") + " " + label) == "resume":
                if resume_selected:
                    continue
                if resume_path and resume_path.exists():
                    actions.append({"op": "upload", "idx": f["idx"], "value": str(resume_path)})
                elif f["required"]:
                    need("Resume upload", "resume")  # config problem: see dry_run
            elif f["required"]:
                need(label or "File upload", "file")  # cannot be answered: see dry_run
            continue
        filled = f["value"]
        if kind == "select":
            sel = f.get("selected") or {}
            filled = "" if is_placeholder(sel.get("label", ""), sel.get("value", ""),
                                          bool(sel.get("disabled"))) else f["value"]
        required = f["required"] or " ".join((f["label"] or "").split()).endswith("*")
        if filled or not required:
            continue  # prefilled by LinkedIn, or optional
        ans = answers.get(normalize_question(label))
        if ans is None:
            need()
        elif kind in ("text", "textarea", "number", "email", "tel", "url"):
            actions.append({"op": "fill", "idx": f["idx"], "value": ans})
        elif kind == "select":
            o = match_option([x for x in f["options"] if x["value"]], ans)
            if o is None:
                need()
            else:
                actions.append({"op": "select", "idx": f["idx"], "value": o["value"]})
        elif kind in ("radio", "checkgroup"):
            o = match_option(f["options"], ans)
            if o is None:
                need()
            else:
                actions.append({"op": "click", "idx": o["idx"]})
        elif kind == "checkbox":
            if ans.strip().lower() in ("yes", "true", "1", "checked"):
                actions.append({"op": "click", "idx": f["idx"]})
            else:
                need()
        else:
            need()
    return actions, missing


# Tag every control inside the open modal with data-ja and describe each field.
COLLECT_JS = r"""
() => {
  const root = document.querySelector('dialog[open]');
  if (!root) return null;
  const txt = e => (e ? (e.innerText || e.textContent || '').trim() : '');
  const out = []; let n = 0; const seenGroups = new Set();
  const labelOf = el => {
    if (el.id) { const l = root.querySelector('label[for="' + CSS.escape(el.id) + '"]'); if (l) return txt(l); }
    const a = el.getAttribute('aria-label'); if (a) return a;
    const p = el.closest('label'); if (p) return txt(p);
    return '';
  };
  for (const el of root.querySelectorAll('input, select, textarea')) {
    const type = (el.type || el.tagName).toLowerCase();
    if (['hidden', 'submit', 'button', 'search'].includes(type)) continue;
    if (type !== 'file' && el.offsetParent === null) continue;
    const req = el.required || /\*\s*$/.test(labelOf(el)) || el.getAttribute('aria-required') === 'true';
    if (type === 'radio' || type === 'checkbox' && el.closest('fieldset') && el.closest('fieldset').querySelectorAll('input[type=checkbox]').length > 1) {
      const fs = el.closest('fieldset');
      const gid = fs || el;
      if (seenGroups.has(gid)) continue; seenGroups.add(gid);
      const inputs = fs ? [...fs.querySelectorAll('input[type=' + type + ']')] : [el];
      // 2026 layout: the question is a <p> just before the fieldset, option text sits in
      // the [role=radio] wrapper and the <label> is empty.
      const prev = fs && fs.previousElementSibling;
      const roleBox = el.closest('[role=radio], [role=checkbox]');
      const legend = (fs ? txt(fs.querySelector('legend') || fs.querySelector('[data-test-form-builder-radio-button-form-component__title]')) : '')
        || (prev && prev.tagName !== 'FIELDSET' ? txt(prev) : '')
        || (roleBox ? roleBox.getAttribute('aria-label') || '' : '') || (fs ? '' : labelOf(el));
      const optText = i => { const b = i.closest('[role=radio], [role=checkbox]'); return labelOf(i) || (b ? txt(b) : '') || i.value; };
      const opts = inputs.map(i => ({label: optText(i), checked: i.checked, idx: String(++n)}));
      inputs.forEach((i, k) => i.setAttribute('data-ja', opts[k].idx));
      out.push({kind: type === 'radio' ? 'radio' : 'checkgroup', label: legend, required: req || /\*\s*$/.test(legend) || (fs && /required/i.test(txt(fs))), options: opts, value: opts.some(o => o.checked) ? 'x' : ''});
      continue;
    }
    el.setAttribute('data-ja', String(++n));
    const f = {kind: el.tagName === 'SELECT' ? 'select' : el.tagName === 'TEXTAREA' ? 'textarea' : type,
               label: labelOf(el), required: req, idx: String(n), value: el.value || '', options: []};
    if (f.kind === 'select') {
      f.options = [...el.options].map(o => ({label: txt(o), value: o.value}));
      const so = el.options[el.selectedIndex];
      f.selected = so ? {label: txt(so), value: so.value, disabled: so.disabled} : {};
    }
    if (type === 'checkbox') f.value = el.checked ? 'x' : '';
    if (type === 'file') {
      let c = el.parentElement, t = '';
      for (let i = 0; i < 3 && c && c !== root; i++, c = c.parentElement) t = txt(c);
      f.context = t.slice(0, 300);
    }
    out.push(f);
  }
  return out;
}
"""

MODAL_HTML_JS = ("() => { const r = document.querySelector('dialog[open]');"
                 " return r ? r.outerHTML : ''; }")
# Page text minus the job description and company blurb, which can mention "captcha" etc.
BODY_TEXT_JS = r"""
() => { if (!document.body) return '';
  const c = document.body.cloneNode(true);
  const sel = '#job-details, .jobs-company__box, [class*="jobs-description"],'
            + ' [class*="description__text"], [class*="jobs-box__html-content"]';
  for (const e of c.querySelectorAll(sel)) e.remove();
  for (const e of c.querySelectorAll('script, style, noscript, code, template, [hidden],'
                                     + ' [aria-hidden="true"], .visually-hidden')) e.remove();
  return c.textContent || ''; }
"""
# Inline validation text LinkedIn shows under a field (not role=alert): never loop on it.
FIELD_ERROR = re.compile(r"this field is required|please (?:enter|make) a (?:valid )?"
                         r"(?:selection|answer|number)|enter a (?:valid|whole|decimal) number",
                         re.IGNORECASE)
# The job description, for tailored answers (D-8); falls back to the main column's text.
DESCRIPTION_JS = r"""
() => { const sel = '#job-details, [class*="jobs-description__content"],'
                  + ' [class*="jobs-box__html-content"], [class*="jobs-description"]';
  const e = document.querySelector(sel) || document.querySelector('main') || document.body;
  return e ? (e.innerText || '').slice(0, 12000) : ''; }
"""
DIALOG_TEXT_JS = ("() => { const r = document.querySelector('dialog[open]');"
                  " return r ? r.innerText : ''; }")
HAS_PASSWORD_JS = "() => !!document.querySelector('input[type=password]')"
# Guest sign-in / join modal (email field only, no password).
HAS_LOGIN_JS = r"""
() => [...document.querySelectorAll('input[name=session_key], input[autocomplete=username],'
                                     + ' [class*="sign-in-modal"]')]
        .some(e => e.offsetParent !== null) """
# A checked radio inside the resume picker (a document card or a file name), not any radio.
RESUME_SELECTED_JS = r"""
() => { const r = document.querySelector('dialog[open]'); if (!r) return false;
  for (const i of r.querySelectorAll('input[type=radio]:checked')) {
    const card = i.closest('[class*="document-upload"], [class*="resume"]');
    if (card && r.contains(card)) return true;
    let c = i.parentElement;
    for (let k = 0; k < 4 && c && c !== r; k++, c = c.parentElement) {
      if (c.tagName === 'FIELDSET' || c.querySelector('fieldset, legend')) break;
      if (/\.(pdf|docx?)\b/i.test(c.innerText || '')) return true;
    }
  }
  return false; }
"""


def _blocked(page) -> str | None:
    return blocked_reason(page.url, page.evaluate(BODY_TEXT_JS), page.evaluate(DIALOG_TEXT_JS),
                          bool(page.evaluate(HAS_PASSWORD_JS)), bool(page.evaluate(HAS_LOGIN_JS)))


def _shot(page, shots_dir: Path, job: Job, n: int, res: Result) -> None:
    shots_dir.mkdir(parents=True, exist_ok=True)
    path = shots_dir / f"linkedin-{job.job_id}-step{n}.png"
    page.screenshot(path=str(path))
    res.screenshots.append(str(path))
    html = page.evaluate(MODAL_HTML_JS)
    (shots_dir / f"linkedin-{job.job_id}-step{n}.html").write_text(html, encoding="utf-8")


def _find_easy_apply(page):
    """The job's own Easy Apply button only: never external Apply or a search filter pill."""
    for sel in ('button.jobs-apply-button:has-text("Easy Apply")',
                'button[aria-label^="Easy Apply to"]'):
        loc = page.locator(sel)
        for i in range(loc.count()):
            if loc.nth(i).is_visible():
                return loc.nth(i)
    return None


def _click_control(page, idx: str) -> None:
    tgt = page.locator(f'dialog[open] [data-ja="{idx}"]')
    tid = tgt.get_attribute("id")
    lab = page.locator(f'dialog[open] label[for="{tid}"]') if tid else None
    safe_click(lab.first if lab is not None and lab.count() else tgt)


def _apply_actions(page, actions: list[dict]) -> None:
    for a in actions:
        loc = page.locator(f'dialog[open] [data-ja="{a["idx"]}"]')
        if a["op"] == "upload":
            loc.set_input_files(a["value"])
        elif a["op"] == "fill":
            loc.fill(a["value"])
        elif a["op"] == "select":
            loc.select_option(value=a["value"])
        elif a["op"] == "click":
            _click_control(page, a["idx"])
        pause()


def _close(page) -> None:
    """Dismiss the modal and discard the draft."""
    dlg = page.locator("dialog[open]")
    btn = dlg.locator('button[aria-label="Dismiss"], button[aria-label="Close"]')
    if btn.count():
        safe_click(btn.first)
    else:
        page.keyboard.press("Escape")
    pause()
    d = page.locator('[role="alertdialog"] button:has-text("Discard"), '
                     'dialog[open] button:has-text("Discard")')
    for i in range(d.count()):
        if d.nth(i).is_visible():
            safe_click(d.nth(i))
            pause()
            return


def _next_button(page):
    btns = page.locator("dialog[open] button")
    nxt = None
    for i in range(btns.count()):
        b = btns.nth(i)
        if not b.is_visible():
            continue
        c = classify_button(b.inner_text(), b.get_attribute("aria-label"))
        if c == "submit":
            return "submit", b
        if c == "next" and nxt is None:
            nxt = b
    return ("next", nxt) if nxt is not None else ("none", None)


def _save_description(page, job: Job, desc_dir: Path | None) -> None:
    if desc_dir is None:
        return
    try:
        text = page.evaluate(DESCRIPTION_JS) or ""
    except Exception:  # noqa: BLE001 - a description is nice to have; never fail the run
        return
    desc_dir.mkdir(parents=True, exist_ok=True)
    head = f"{job.title}\n{job.company}\n{job.location}\n{job.url}\n\n"
    (desc_dir / f"linkedin-{job.job_id}.txt").write_text(head + text, encoding="utf-8")


def dry_run(page, job: Job, answers: dict[str, str], resume_path: Path | None,
            shots_dir: Path, desc_dir: Path | None = None) -> Result:
    res = Result("failed")
    try:
        page.goto(job.url, wait_until="domcontentloaded")
        pause()
        why = _blocked(page)
        if why:
            _shot(page, shots_dir, job, 0, res)
            return Result("blocked", why, res.screenshots)
        if not on_job_page(page.url, job.job_id):
            _shot(page, shots_dir, job, 0, res)
            return Result("no-easy-apply", f"redirected away from the job (closed?): {page.url}",
                          res.screenshots)
        btn = _find_easy_apply(page)
        if btn is not None:
            _save_description(page, job, desc_dir)
        if btn is None:
            _shot(page, shots_dir, job, 0, res)
            closed = closed_reason(page.evaluate(BODY_TEXT_JS))
            return Result("no-easy-apply", closed or "no Easy Apply button on the page",
                          res.screenshots)
        safe_click(btn)
        pause()
        page.wait_for_selector("dialog[open]", timeout=10000)
        if not is_easy_apply_dialog(page.evaluate(DIALOG_TEXT_JS)):
            _shot(page, shots_dir, job, 0, res)
            _close(page)
            return Result("unsupported", "dialog is not the Easy Apply form (external apply?)",
                          res.screenshots)
        for step in range(1, MAX_STEPS + 1):
            why = _blocked(page)
            if why:
                _shot(page, shots_dir, job, step, res)
                return Result("blocked", why, res.screenshots)
            fields = page.evaluate(COLLECT_JS) or []
            actions, missing = decide_step(fields, answers,
                                           bool(page.evaluate(RESUME_SELECTED_JS)), resume_path)
            if any(is_sensitive(m["question"]) or m["kind"] == "password" for m in missing):
                _shot(page, shots_dir, job, step, res)
                return Result("blocked", "sensitive field (password/code) asked", res.screenshots)
            if any(m["kind"] == "resume" for m in missing):
                _shot(page, shots_dir, job, step, res)
                _close(page)
                return Result("failed", "resume required but resume_path is not set or missing",
                              res.screenshots)
            files = [m["question"] for m in missing if m["kind"] == "file"]
            if files:  # an answer cannot fix this: do not loop needs-answer <-> queued
                _shot(page, shots_dir, job, step, res)
                _close(page)
                return Result("unsupported", "file upload asked (not a resume): "
                              + "; ".join(files), res.screenshots)
            if missing:
                _shot(page, shots_dir, job, step, res)
                _close(page)
                names = "; ".join(m["question"] for m in missing)
                return Result("needs-answer", names, res.screenshots, missing)
            _apply_actions(page, actions)
            _shot(page, shots_dir, job, step, res)
            kind, b = _next_button(page)
            if kind == "submit":
                _close(page)  # final step reached: never click it
                return Result("filled", f"reached final step {step}; closed without submitting",
                              res.screenshots)
            if b is None:
                _close(page)
                return Result("failed", f"no Next/Review button on step {step}", res.screenshots)
            safe_click(b)
            pause()
            err = page.locator('dialog[open] [role="alert"]:visible, '
                               'dialog[open] [aria-invalid="true"]')
            inline = FIELD_ERROR.search(page.evaluate(DIALOG_TEXT_JS) or "")
            if err.count() or inline:
                _shot(page, shots_dir, job, step + 100, res)
                _close(page)
                msg = inline.group(0) if inline else _clean_label(err.first.inner_text())
                return Result("failed", "form error after Next: " + msg[:120], res.screenshots)
        _close(page)
        return Result("failed", f"more than {MAX_STEPS} steps", res.screenshots)
    except ClickRefused as e:
        return Result("failed", str(e), res.screenshots)
    except Exception as e:  # noqa: BLE001 - selector drift etc.: report, keep a screenshot
        try:
            _shot(page, shots_dir, job, 99, res)
        except Exception:  # noqa: BLE001, S110
            pass
        return Result("failed", f"{type(e).__name__}: {str(e)[:200]}", res.screenshots)


RETRYABLE = ("queued", "needs-answer", "dry-run-failed")  # statuses --job may run


def pick_job(store, job_id: str | None):
    """Return (row, None) or (None, why). Default: first queued Easy Apply job not yet filled."""
    if job_id:
        rows = [r for r in store.jobs(limit=100_000) if r["job_id"] == job_id]
        if not rows:
            return None, f"job {job_id} not found"
        li = [r for r in rows if r["platform"] == "linkedin"]
        if not li:
            return None, f"job {job_id} is on {rows[0]['platform']}, not linkedin"
        r = li[0]
        if not r["easy_apply"]:
            return None, f"job {job_id} is not Easy Apply"
        if r["status"] not in RETRYABLE:
            return None, f"job {job_id} has status {r['status']} (need {' or '.join(RETRYABLE)})"
        return r, None
    done = {e["job_id"] for e in store.conn.execute(
        "SELECT job_id FROM status_log WHERE status = 'dry-run-filled'")}
    for r in store.jobs(status="queued", limit=100_000):
        if r["platform"] == "linkedin" and r["easy_apply"] and r["job_id"] not in done:
            return r, None
    return None, "no queued Easy Apply job left to try"


def record(store, job: Job, res: Result) -> None:
    """Store the outcome of one dry run. Dry-run statuses never read as real applications."""
    p, j = job.platform, job.job_id
    store.clear_questions(p, j)  # questions from an earlier run no longer apply
    if res.outcome == "needs-answer":
        for q in res.questions:
            store.add_pending_question(p, j, q["question"], q["kind"], q["options"])
        store.set_status(p, j, "needs-answer", res.reason)
    elif res.outcome == "filled":
        store.log_event(p, j, "dry-run-filled", res.reason)
    elif res.outcome == "blocked":
        store.set_status(p, j, "paused-blocked", res.reason)
    elif res.outcome == "no-easy-apply":
        store.set_status(p, j, "no-easy-apply", res.reason)
    elif res.outcome == "unsupported":
        store.set_status(p, j, "unsupported", res.reason)
    else:
        store.set_status(p, j, "dry-run-failed", res.reason)


def run(cfg, store, job_id: str | None, dry: bool) -> int:
    """Run one dry run against one job in the agent's Chrome profile."""
    from datetime import date

    from playwright.sync_api import sync_playwright

    if not dry:
        raise NotImplementedError("real submit is not implemented; use --dry-run")
    row, why = pick_job(store, job_id)
    if row is None:
        print(f"apply: {why}")
        return 1
    job = Job(row["platform"], row["job_id"], row["title"], row["company"], row["location"],
              row["url"], bool(row["easy_apply"]))
    print(f"apply (dry run): {job.title} - {job.company} [{job.job_id}]")
    shots = cfg.root / "screenshots" / date.today().isoformat()
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            str(cfg.browser_profile), channel="chrome", headless=False, no_viewport=True)
        try:
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            res = dry_run(page, job, store.get_answers(job.company), cfg.resume_path, shots,
                          cfg.root / "data" / "jobs")
        finally:
            ctx.close()
    record(store, job, res)
    print(f"outcome: {res.outcome}\nreason: {res.reason}")
    for s in res.screenshots:
        print(f"screenshot: {s}")
    for q in res.questions:
        print(f"question: {q['question']} ({q['kind']}) options={q['options']}")
    return 1 if res.outcome in ("blocked", "failed") else 0
