---
name: spec-keeper
description: Lead only, inline (not an agent). Folds this session's handoff notes into docs/decisions.md, docs/inventory.md and docs/HANDOFF.md, then archives the notes. Run as part of session-end.
---

# Spec keeper

Run inline as the lead. Do not delegate: it needs the session's judgement.

1. **Collect.** List this session's task notes: `docs/handoffs/*.md` except `*-session-lead-*.md`. Read each (they are short).
2. **Decisions.** For each real decision (from notes' `Decisions:` lines and from what the user decided in this session):
   - Find the next id: Grep `^## D-` in `docs/decisions.md` and take the last (entries are appended in order), then add one.
   - Check it is new: grep `docs/decisions.md` for its keywords. If it changes an old one, add a new entry that says `Replaces D-n` and add `Replaced by D-m` under the old heading.
   - Append:
     ```
     ## D-n (YYYY-MM-DD) Short title
     Decision: ...
     Rejected: ...
     Why: ...
     ```
   Never read `decisions.md` whole.
3. **Inventory.** Apply each note's `Inventory:` line to the `Feature | Status | Notes` table in `docs/inventory.md` (add rows for new features).
4. **HANDOFF.** Add only *new* gotchas to `docs/HANDOFF.md` `## Gotchas` (one line each: what bites, what to do instead). Update `## Architecture` only if the structure changed. Leave `## Live session` alone (a hook owns it).
5. **Archive.** Move the task notes into `docs/handoffs/archive/` (`git mv` if tracked). The lead note is handled by `session-end`.
6. Report in at most 5 lines: D-ids added, inventory rows changed, gotchas added, notes archived.
