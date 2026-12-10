---
name: handoff
description: End of every agent task. Writes a short handoff note to docs/handoffs/<date>-<task>.md in a fixed format and replies with its path. Use when an agent finishes, stops at a limit, or gets a context guard warning.
---

# Handoff

Write `docs/handoffs/<YYYY-MM-DD>-<task-slug>.md` (absolute path; create the folder if missing). Under ~15 lines. No pasted code: point to it.

```
# <task> (<YYYY-MM-DD>, <agent type>)
Done: <one or two lines: what now works>
Files: <paths changed, comma-separated>
Key places: <3-6 entry points as file:function>
Checks: <commands actually run> -> <PASS/FAIL counts>
Not done: <what is left, or "nothing">
Decisions: <choices made that the lead should record, or "none">
Inventory: <feature - new status, or "no change">
```

Rules:
- `Checks` lists only commands you actually ran in this task, with their result. If you ran none, write `none run`.
- `Not done` is honest: a stop at a tool-call or context limit is "not done", with what is left.
- `Decisions` are proposals; the lead records them through `spec-keeper`. Do not edit `docs/decisions.md`, `docs/inventory.md` or `docs/HANDOFF.md` yourself.

Reply to the lead with the note's path and at most 5 lines.
