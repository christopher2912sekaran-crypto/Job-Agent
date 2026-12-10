# Handoff

Start here. Read this, docs/GOAL.md and the newest lead note in docs/handoffs/.

## Onboarding
- What it is: Reads Gmail for job openings (LinkedIn first, then Naukri and others), scores them against the user profile, and applies to approved ones. Plan: docs/PLAN.md.
- How to run it: see CLAUDE.md, Commands.

## Architecture
- Planned (no code yet): Gmail ingest -> parsers -> SQLite jobs DB -> Claude scorer -> review queue -> Playwright apply adapters; reply tracker updates status. See docs/PLAN.md.

## Gotchas
<!-- One line each, newest last: - thing that bites - what to do instead -->

## Live session

Live session: none
