import sqlite3

from job_agent.models import Job
from job_agent.store.db import Store
from job_agent.tailor import _json_block, check_draft


def _store_with_job(company="Acme Corp"):
    s = Store(":memory:")
    s.add_job(Job("linkedin", "1", "t", company, "l", "u", True))
    s.set_status("linkedin", "1", "needs-answer")
    s.add_pending_question("linkedin", "1", "Why Acme?", "textarea", None)
    return s


def test_drafts_are_unapproved_and_hidden_from_real_submit():
    s = _store_with_job()
    assert s.set_answer("Why Acme?", "Because.", source="drafted", company="Acme Corp")
    assert s.get_answers("acme  corp") == {"why acme?": "Because."}
    assert s.get_answers("Acme Corp", approved_only=True) == {}
    assert s.get_answers("Other") == {}
    assert s.jobs()[0]["status"] == "queued"  # last open question answered
    s.approve("why acme?", "Acme Corp")
    assert s.get_answers("Acme Corp", approved_only=True) == {"why acme?": "Because."}
    assert s.drafts() == []


def test_draft_never_replaces_user_answer():
    s = Store(":memory:")
    s.set_answer("Years of Python?", "6")
    assert not s.set_answer("Years of Python?", "4", source="drafted")
    assert s.get_answers() == {"years of python?": "6"}


def test_company_answer_requeues_only_that_company():
    s = _store_with_job()
    s.add_job(Job("linkedin", "2", "t", "Other", "l", "u", True))
    s.set_status("linkedin", "2", "needs-answer")
    s.add_pending_question("linkedin", "2", "Why Acme?", "textarea", None)
    s.set_answer("Why Acme?", "x", source="drafted", company="Acme Corp")
    st = {r["job_id"]: r["status"] for r in s.jobs()}
    assert st == {"1": "queued", "2": "needs-answer"}


def test_edit_on_review_becomes_user_answer():
    s = Store(":memory:")
    s.set_answer("Notice?", "60", source="drafted")
    s.approve("notice?", "", "30 days")
    assert s.get_answers(approved_only=True) == {"notice?": "30 days"}
    assert not s.set_answer("Notice?", "90", source="drafted")


def test_migration_keeps_old_answers(tmp_path):
    db = tmp_path / "old.db"
    c = sqlite3.connect(db)
    c.execute("CREATE TABLE answers (question_key TEXT PRIMARY KEY, question TEXT NOT NULL,"
              " answer TEXT NOT NULL, updated_at TEXT NOT NULL)")
    c.execute("INSERT INTO answers VALUES ('q', 'Q', 'A', 'now')")
    c.commit()
    c.close()
    s = Store(db)
    assert s.get_answers(approved_only=True) == {"q": "A"}


def test_check_draft():
    years = {"question": "How many years of Python?", "kind": "text", "options": []}
    assert check_draft(years, "About 6 years") == "6"
    assert check_draft(years, "unknown") is None
    yn = {"question": "Can you relocate?", "kind": "radio", "options": ["Yes", "No"]}
    assert check_draft(yn, "yes") == "Yes"
    assert check_draft(yn, "Maybe") is None
    free = {"question": "Summary", "kind": "textarea", "options": []}
    assert check_draft(free, "Call me on +91 98765 43210") is None
    assert check_draft(free, "mail me at a.b@example.com") is None
    assert check_draft({"question": "Enter the verification code", "kind": "text",
                        "options": []}, "1234") is None


def test_json_block():
    assert _json_block('text ```json\n{"answers": []}\n``` tail') == {"answers": []}
    assert _json_block("no json here") is None
