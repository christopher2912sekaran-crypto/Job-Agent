import pytest

from job_agent.apply.linkedin import ClickRefused, _clean_label, guard_click
from job_agent.models import Job
from job_agent.store.db import Store, normalize_question


def test_normalize():
    assert normalize_question("  Years of   Python experience *") == "years of python experience"


def test_clean_label_dedupes():
    assert _clean_label("Email address Email address") == "Email address"


def test_answers_and_pending():
    s = Store(":memory:")
    s.add_pending_question("linkedin", "1", "Notice period? *", "text", None)
    assert len(s.pending_questions()) == 1
    s.set_answer("Notice period?", "30 days")
    assert s.get_answers() == {"notice period?": "30 days"}
    assert s.pending_questions() == []


def test_log_event_keeps_status():
    s = Store(":memory:")
    s.add_job(Job("linkedin", "1", "t", "c", "l", "u", True))
    s.set_status("linkedin", "1", "queued")
    s.log_event("linkedin", "1", "dry-run-filled", "ok")
    assert s.jobs()[0]["status"] == "queued"
    n = s.conn.execute("SELECT COUNT(*) FROM status_log WHERE status='dry-run-filled'")
    assert n.fetchone()[0] == 1


@pytest.mark.parametrize("text", ["Submit application", "SUBMIT", "x"])
def test_guard(text):
    if text == "x":
        guard_click(text, None, "Next")
    else:
        with pytest.raises(ClickRefused):
            guard_click(text)
    with pytest.raises(ClickRefused):
        guard_click("", "Submit application")


# ---- fix round ----
from pathlib import Path

from job_agent.apply import linkedin as li
from job_agent.cli import main


def _f(kind, label, required=True, value="", options=(), **kw):
    return {"kind": kind, "label": label, "required": required, "value": value, "idx": "1",
            "options": [dict(o, idx=str(i + 10)) for i, o in enumerate(options)], **kw}


def test_clean_label_exact_halves_only():
    assert _clean_label("Years Years") == "Years"
    assert _clean_label("Do you Do you know") == "Do you Do you know"


def test_match_exact_only():
    opts = [{"label": "Yes"}, {"label": "Yes, relocate"}]
    assert li.match_option(opts, " yes ")["label"] == "Yes"
    assert li.match_option([{"label": "Yes, relocate"}], "yes") is None


def test_select_placeholder():
    assert li.is_placeholder("", "", True)
    assert li.is_placeholder("Select an option", "x")
    assert not li.is_placeholder("India (+91)", "in")


def test_decide_needs_answer_and_fill():
    sel = _f("select", "Country*", options=[{"label": "A", "value": "a"}],
             selected={"label": "Select an option", "value": ""})
    acts, miss = li.decide_step([sel], {}, False, None)
    assert miss[0]["question"] == "Country*" and miss[0]["options"] == ["A"] and not acts
    acts, miss = li.decide_step([_f("text", "Years?*")], {"years?": "6"}, False, None)
    assert acts == [{"op": "fill", "idx": "1", "value": "6"}] and not miss
    acts, miss = li.decide_step([_f("text", "Years?*", value="6")], {}, False, None)
    assert not acts and not miss


def test_file_rules(tmp_path):
    cv = tmp_path / "cv.pdf"
    cv.write_text("x")
    acts, _ = li.decide_step([_f("file", "Upload", context="Resume")], {}, False, cv)
    assert acts[0]["op"] == "upload"
    acts, miss = li.decide_step([_f("file", "Upload", context="Cover letter")], {}, False, cv)
    assert not acts and miss[0]["kind"] == "file"
    acts, miss = li.decide_step([_f("file", "Upload", False, context="Portfolio")], {}, False, cv)
    assert not acts and not miss


def test_classify_button():
    assert li.classify_button("Submit application") == "submit"
    assert li.classify_button("Next") == "next"
    assert li.classify_button("Review") == "next"
    assert li.classify_button("Back") == "other"


def test_blocked_reason():
    assert li.blocked_reason("https://www.linkedin.com/checkpoint/x", "")
    assert li.blocked_reason("https://x/jobs", "", has_password=True)  # staged-check: ok
    assert li.blocked_reason("https://x/jobs", "a" * 9000 + " unusual activity")
    assert li.blocked_reason("https://x/jobs", "", "Security verification")
    assert li.blocked_reason("https://x/jobs", "fine") is None


def test_sensitive_refused():
    s = Store(":memory:")
    with pytest.raises(ValueError):
        s.set_answer("Enter your password", "x")
    s.add_pending_question("linkedin", "1", "Verification code", "text")
    assert s.pending_questions() == []


def test_answers_complete_requeues():
    s = Store(":memory:")
    s.add_job(Job("linkedin", "1", "t", "c", "l", "u", True))
    s.set_status("linkedin", "1", "needs-answer", "q")
    s.add_pending_question("linkedin", "1", "Q1", "text")
    s.set_answer("Q1", "a")
    assert s.jobs()[0]["status"] == "queued"


def test_pick_job_validation():
    s = Store(":memory:")
    s.add_job(Job("linkedin", "1", "t", "c", "l", "u", True))
    s.add_job(Job("linkedin", "2", "t", "c", "l", "u", False))
    s.set_status("linkedin", "1", "queued")
    s.set_status("linkedin", "2", "queued")
    assert li.pick_job(s, "2")[0] is None
    assert li.pick_job(s, "9")[0] is None
    assert li.pick_job(s, "1")[0]["job_id"] == "1"
    s.log_event("linkedin", "1", "dry-run-filled", "ok")
    assert li.pick_job(s, None)[0] is None
    s.set_status("linkedin", "1", "applied")
    assert li.pick_job(s, "1")[0] is None


def test_record_outcomes():
    s = Store(":memory:")
    j = Job("linkedin", "1", "t", "c", "l", "u", True)
    s.add_job(j)
    li.record(s, j, li.Result("blocked", "r"))
    assert s.jobs()[0]["status"] == "paused-blocked"
    li.record(s, j, li.Result("failed", "r"))
    assert s.jobs()[0]["status"] == "failed"


def test_non_dry_raises():
    with pytest.raises(NotImplementedError):
        li.run(None, None, None, False)


def test_apply_requires_dry_run():
    with pytest.raises(SystemExit):
        main(["apply"])
    assert Path(__file__).exists()
