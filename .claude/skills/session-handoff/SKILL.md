---
name: session-handoff
description: Hand the work to a fresh Claude tab in the same VS Code window and close this one. Use after session-end has written the lead note, when the note has a next task and no stop condition holds.
---

# Session handoff

Tools: `"C:/Python314/python.exe" "C:/Users/night/Pet Projects/Claude Setup/claude-code-setup/scripts/handoff_tab.py"` (below: `TAB`) and, on Windows without the bridge,
`powershell -NoProfile -ExecutionPolicy Bypass -File "C:/Users/night/Pet Projects/Claude Setup/claude-code-setup/scripts/open_tab.ps1" -Folder <folder>`.
`<root>` is the project's absolute path, as the VS Code window has it open.

## Sending

1. **Stop checks.** Do not hand off, and say why in the lead note, if any holds:
   - a `HANDOFF_STOP` file in the project root (stops all chains) or in this chain's notes folder (this chain only);
   - the lead note has no next task, or its next task needs the user;
   - the chain count is 25 or more today (UTC). The count restarts at 1 when the message that started this
     session came on an earlier UTC day: the budget resets at 00:00 UTC;
   - `docs/GOAL.md` is signed off and has no `- [ ]` left.
2. **Title:** `Sprint <N+1> - <task, at most 6 words>`.
3. **Snapshot** ListAgents once; keep the names.
4. **Open one tab:** `TAB open <root>`. Exit 2 means no bridge window: run `open_tab.ps1` once with the folder name.
   If that refuses (exit 1 or 3), stop and put "open the next tab by hand" under Needs user. Never open a second
   tab while one may still be starting (a tab can take 30 s to 5 min): that makes a duplicate.
5. **Wait:** run `TAB wait-new <root> --timeout 600` with `run_in_background: true` and end the turn. Do not call
   ListAgents before the notice. Then call it once (at most 2 more times if the name is not there yet) and pick a
   name not in the snapshot whose prefix (the folder part) equals your own. If the prefix differs, the tab is in
   the wrong window: do not send; note it under Needs user.
6. **Send** with `notify_when_idle: true`:
   ```
   Title: <title>
   Mode: autonomous
   Chain: <n+1>
   Read <lead note path> and continue; follow C:/Users/night/Pet Projects/Claude Setup/claude-code-setup/docs/autonomous-mode.md.
   Reply "received: <title>. Run close-self now."
   ```
7. **On "received"**, run `TAB close-self <root>` and do nothing after it. (It closes this tab after 8 s, so the
   turn can end first.)
