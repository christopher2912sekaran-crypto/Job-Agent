"""The agent's own Chrome profile (browser-profile/, gitignored), driven by Playwright (D-5).

The user signs in by hand once with `job-agent login <platform>`; the agent never sees passwords.
"""

from __future__ import annotations

from pathlib import Path

LOGIN_URLS = {"linkedin": "https://www.linkedin.com/login"}


def open_for_login(profile_dir: Path, platform: str) -> None:
    """Open a visible Chrome window on the platform's sign-in page; return when it is closed."""
    from playwright.sync_api import sync_playwright

    profile_dir.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            str(profile_dir), channel="chrome", headless=False, no_viewport=True
        )
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto(LOGIN_URLS[platform])
        ctx.wait_for_event("close", timeout=0)
