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


def test_star_label_means_required():
    yn = ({"label": "Yes", "checked": False}, {"label": "No", "checked": False})
    f = _f("radio", "Background check ok?*", required=False, options=yn)
    _, miss = li.decide_step([f], {}, False, None)
    assert miss and miss[0]["kind"] == "radio"
    _, miss = li.decide_step([_f("radio", "Optional?", required=False, options=yn)], {},
                             False, None)
    assert not miss


def test_field_error_text():
    assert li.FIELD_ERROR.search("Yes No This field is required Back Review")
    assert not li.FIELD_ERROR.search("Additional Questions Back Review")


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
    assert s.jobs()[0]["status"] == "dry-run-failed"
    li.record(s, j, li.Result("no-easy-apply", "r"))
    assert s.jobs()[0]["status"] == "no-easy-apply"
    li.record(s, j, li.Result("unsupported", "r"))
    assert s.jobs()[0]["status"] == "unsupported"


def test_review_word_boundary_and_login():
    assert li.classify_button("Preview") == "other"
    assert li.classify_button("Review your application") == "next"
    assert li.blocked_reason("https://x/jobs", "", has_login=True)


def test_one_time_not_too_broad():
    from job_agent.store.db import is_sensitive
    assert not is_sensitive("Are you open to one-time travel?")
    assert is_sensitive("Enter the one-time code")


def test_non_resume_file_is_file_kind():
    f = {"kind": "file", "label": "Cover letter", "required": True, "idx": "1",
         "value": "", "options": [], "context": "Upload cover letter"}
    _, missing = li.decide_step([f], {}, False, None)
    assert missing[0]["kind"] == "file"


def test_pick_job_prefers_linkedin_row():
    s = Store(":memory:")
    s.add_job(Job("naukri", "7", "t", "c", "l", "u", False))
    s.add_job(Job("linkedin", "7", "t", "c", "l", "u", True))
    s.set_status("linkedin", "7", "queued")
    assert li.pick_job(s, "7")[0]["platform"] == "linkedin"


def test_non_dry_raises():
    with pytest.raises(NotImplementedError):
        li.run(None, None, None, False)


def test_apply_requires_dry_run():
    with pytest.raises(SystemExit):
        main(["apply"])
    assert Path(__file__).exists()


def test_on_job_page_and_closed():
    assert li.on_job_page("https://www.linkedin.com/jobs/view/123/", "123")
    assert not li.on_job_page("https://www.linkedin.com/jobs/search/?currentJobId=123", "123")
    assert li.on_job_page("https://www.linkedin.com/jobs/view/eng-at-co-123/?x=1", "123")
    assert li.on_job_page("https://www.linkedin.com/comm/jobs/view/123", "123")
    assert not li.on_job_page("https://evil.site/x/jobs/view/123/", "123")
    assert not li.on_job_page("https://www.linkedin.com/redir?u=/jobs/view/123/", "123")
    assert li.is_easy_apply_dialog("Apply to Proximity Works\nContact info")
    assert not li.is_easy_apply_dialog("Share your profile? Continue to apply on company site")
    assert not li.is_easy_apply_dialog("Save this job?")
    assert not li.on_job_page("https://www.linkedin.com/jobs/view/1234/", "123")
    assert not li.on_job_page("https://www.linkedin.com/jobs/collections/remote/", "123")
    assert li.closed_reason("Unable to load the page. Job id provided may not be valid")
    assert li.closed_reason("Senior engineer, apply now") is None


def test_missing_resume_is_config_failure():
    f = {"kind": "file", "label": "Upload resume", "required": True, "idx": "1",
         "value": "", "options": [], "context": "Resume"}
    _, missing = li.decide_step([f], {}, False, None)
    assert missing[0]["kind"] == "resume"
    assert li.classify_button("Continue to next step") == "next"


def test_pick_job_retry_rules_and_stale_questions():
    s = Store(":memory:")
    j = Job("linkedin", "1", "t", "c", "l", "u", True)
    s.add_job(j)
    s.set_status("linkedin", "1", "dry-run-failed")
    assert li.pick_job(s, "1")[0] is not None
    s.add_pending_question("linkedin", "1", "Cover letter", "file")
    li.record(s, j, li.Result("unsupported", "file upload asked"))
    assert li.pick_job(s, "1")[0] is None
    assert s.pending_questions() == []
