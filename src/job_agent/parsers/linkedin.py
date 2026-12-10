"""LinkedIn job-alert emails (jobalerts-noreply@linkedin.com), plain-text part.

Each job card looks like:

    <title>
    <company>
    <location>

    <insight lines, e.g. "2 company alumni", "Apply with resume & profile">
    View job: https://www.linkedin.com/comm/jobs/view/<id>/?<tracking>

Cards are separated by a line of dashes. The first card also carries the greeting.
"""

from __future__ import annotations

import re

from job_agent.models import Job

SENDER_QUERY = "from:jobalerts-noreply@linkedin.com"

_SEPARATOR = re.compile(r"^\s*-{10,}\s*$", re.MULTILINE)
_VIEW_JOB = re.compile(r"View job:\s*(https?://\S*?/jobs/view/(\d+)\S*)")
_EASY_APPLY = "Apply with resume & profile"
# Lines LinkedIn adds under a card. When a card has no blank line before them, they would
# otherwise be read as the location.
_INSIGHT = re.compile(
    r"^(Apply with resume & profile|This company is actively hiring|Be an early applicant"
    r"|Actively recruiting|\d+ (company|school) alumni|\d+ connections?|Promoted)$",
    re.IGNORECASE,
)


def canonical_url(job_id: str) -> str:
    return f"https://www.linkedin.com/jobs/view/{job_id}/"


def parse(text: str) -> list[Job]:
    text = re.sub(r"\r+\n", "\n", text).replace("\r", "\n")
    jobs: list[Job] = []
    seen: set[str] = set()
    for chunk in _SEPARATOR.split(text):
        m = _VIEW_JOB.search(chunk)
        if not m:
            continue
        job_id = m.group(2)
        if job_id in seen:
            continue
        card = _card_lines(chunk[: m.start()])
        if card is None:
            continue
        title, company, location = card
        seen.add(job_id)
        jobs.append(
            Job(
                platform="linkedin",
                job_id=job_id,
                title=title,
                company=company,
                location=location,
                url=canonical_url(job_id),
                easy_apply=_EASY_APPLY in chunk,
            )
        )
    return jobs


def _card_lines(head: str) -> tuple[str, str, str] | None:
    """The first paragraph with at least 3 lines; its last 3 are title, company, location."""
    paragraph: list[str] = []
    for line in head.splitlines() + [""]:
        if line.strip():
            if not _INSIGHT.match(line.strip()):
                paragraph.append(line.strip())
            continue
        if len(paragraph) >= 3:
            title, company, location = paragraph[-3:]
            return title, company, location
        paragraph = []
    return None
