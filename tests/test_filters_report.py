from datetime import date

from job_agent import filters, report
from job_agent.filters import Preferences
from job_agent.models import Job
from job_agent.store.db import Store

AI = Job("linkedin", "1", "AI Engineer", "Acme", "Chennai, India", "https://x/1/", True)
INTERN = Job("linkedin", "2", "Cloud Engineer Intern", "Beta", "Remote", "https://x/2/")


def test_default_preferences_pass_everything(tmp_path):
    prefs = filters.load(tmp_path / "missing.yaml")
    assert filters.check(AI, prefs) is None
    assert filters.check(INTERN, prefs) is None


def test_load_and_excludes(tmp_path):
    p = tmp_path / "preferences.yaml"
    p.write_text("exclude_title_keywords: [Intern]\nexclude_companies: [ACME]\n", encoding="utf-8")
    prefs = filters.load(p)
    assert filters.check(INTERN, prefs) == "title has 'intern'"
    assert filters.check(AI, prefs) == "company 'Acme' excluded"


def test_include_and_location():
    prefs = Preferences(include_title_keywords=["cloud"], locations=["remote"])
    assert filters.check(AI, prefs) == "title matches no include keyword"
    assert filters.check(INTERN, prefs) is None
    assert filters.check(AI, Preferences(locations=["remote"])).startswith("location")


def test_status_log_and_report():
    s = Store(":memory:")
    s.add_job(AI, source_email="m1")
    s.add_job(INTERN, source_email="m1")
    s.set_status("linkedin", "1", "applied")
    s.set_status("linkedin", "2", "needs-answer", "years of experience?")
    assert s.counts() == {"linkedin": {"applied": 1, "needs-answer": 1}}
    text = report.build(s, date.today())
    assert "New jobs found: 2" in text
    assert "Applied: 1 (linkedin 1)" in text
    assert "AI Engineer - Acme" in text
    assert "needs-answer: [linkedin] Cloud Engineer Intern" in text
    assert "years of experience?" in text
    assert "Applied: 0 (none)" in report.build(s, date(2000, 1, 1))


def test_report_dry_runs_section():
    s = Store(":memory:")
    s.add_job(AI, source_email="m1")
    s.add_job(INTERN, source_email="m1")
    s.set_status("linkedin", "1", "dry-run-failed", "form error")
    s.set_status("linkedin", "2", "paused-blocked", "captcha")
    text = report.build(s, date.today())
    dry = text.split("## Dry runs")[1].split("##")[0]
    assert "dry-run-failed" in dry and "form error" in dry
    problems = text.split("## Failed, blocked")[1].split("##")[0]
    assert "paused-blocked" in problems and "dry-run-failed" not in problems
    assert "Applied: 0 (none)" in text
