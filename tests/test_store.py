from job_agent.models import Job
from job_agent.store.db import Store

JOB = Job("linkedin", "42", "AI Engineer", "Acme", "India", "https://x/42/", True)


def test_add_job_dedupes():
    s = Store(":memory:")
    assert s.add_job(JOB) is True
    assert s.add_job(JOB) is False
    assert s.counts() == {"linkedin": {"new": 1}}


def test_email_marking():
    s = Store(":memory:")
    assert not s.email_seen("m1")
    s.mark_email("m1", "sender", "subject", 6)
    assert s.email_seen("m1")
