from pathlib import Path

from job_agent.parsers import linkedin

FIXTURE = Path(__file__).parent / "fixtures" / "linkedin_alert.txt"


def _jobs():
    return linkedin.parse(FIXTURE.read_bytes().decode("utf-8"))


def test_parses_every_card():
    assert [j.job_id for j in _jobs()] == ["1111111111", "2222222222", "3333333333"]


def test_first_card_skips_greeting():
    j = _jobs()[0]
    assert (j.title, j.company, j.location) == ("Cloud Engineer", "Acme", "India")
    assert not j.easy_apply


def test_easy_apply_card_with_insight_paragraph():
    j = _jobs()[1]
    assert (j.title, j.company, j.location) == ("AI Engineer", "Beta Labs, Inc.", "Bengaluru")
    assert j.easy_apply


def test_easy_apply_line_without_blank_line_is_not_location():
    j = _jobs()[2]
    assert (j.title, j.company, j.location) == ("DevOps Engineer", "Gamma", "India")
    assert j.easy_apply


def test_url_is_canonical_without_tracking():
    assert _jobs()[0].url == "https://www.linkedin.com/jobs/view/1111111111/"
