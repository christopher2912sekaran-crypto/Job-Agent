---
name: workspace-resume
description: Start (or restart) every member session of a multi-repo effort from its WORKSPACE.md, one tab at a time, then send each member its note, peers and board items and exit. A starter, not a hub. Use when the user asks to resume an effort, from orchestrate's Resume, or from the daily budget restart.
---

# Workspace resume

The effort folder is `<workspace repo>/<effort>/` with `WORKSPACE.md` and `RESUME_LOG.md`. Tools:
`STATUS` = `"C:/Python314/python.exe" "C:/Users/night/Pet Projects/Claude Setup/claude-code-setup/scripts/workspace_status.py"`,
`TAB` = `"C:/Python314/python.exe" "C:/Users/night/Pet Projects/Claude Setup/claude-code-setup/scripts/handoff_tab.py"`.

You start members and leave. You never relay messages between members, never edit their repos, never wait on
their work.

## 1. Check from files and git, never from messages
1. `STATUS check <effort>`: on errors, fix the WORKSPACE.md format (only this skill and `orchestrate` edit it) or
   stop with the errors under Needs user.
2. `Status:` must be `signed off`. Draft, paused or done: stop and say so. A `Freeze:` other than `none` goes in
   every member's message.
3. `STATUS status <effort>` for the digest. Apply its "Board updates to apply" lines to the Board (members
   report; you edit).
4. For each member whose Mode is `chain` or `interactive` (skip `paused`, `done`):
   - `git -C <folder> status --short | tail -5` and `git -C <folder> log -1 --format=%cr`;
   - its newest lead note (path from the Lead notes column) and the note's `Next`;
   - running already? `TAB windows`, then ListAgents once: a session whose name has the folder prefix, or a
     transcript under `~/.claude/projects/<folder slug>/` changed in the last 15 min, means **running: do not
     open a tab there**. Record its live name.
   - Its next board row: `STATUS next <effort> <folder name>` when the lead note has no next task.

## 2. Open one tab at a time
Order: contract owners first (Contracts table), then the rest in Members order. For each member that is not
running and has a next task:
1. Snapshot ListAgents names.
2. `TAB open <folder>` (exit 2: `open_tab.ps1 -Folder <name>` once; refused: Needs user "open <folder> by hand").
3. `TAB wait-new <folder> --timeout 600` with `run_in_background: true`; end the turn. On the notice, ListAgents
   once and take the new name whose prefix is the folder name. Never open the next tab before this one is found.
4. Write its live name into the Board's `Live session` column for its row.

## 3. Send once all names are known
To each started member, one message. The `Mode: autonomous` line goes only to `Mode: chain` members; leave it
out for `interactive` ones (they answer their user, not you):
```
Title: Sprint <N+1> - <task>
Mode: autonomous
Chain: 1
Effort: <effort> (<workspace repo path>/<effort>/WORKSPACE.md)
Read <lead note path> and continue. Board item #<n>: <item>.
Peers: <role> - <folder> - <live name>, one per line.
Freeze: <line>. Never block on a peer: build against the contract or a fake.
End each lead note with "Board item #n: done|doing|blocked".
```
Running members get only the new peer names, and only if their peers changed. No `notify_when_idle`.

## 4. Log and exit
Append to `RESUME_LOG.md`: `## <YYYY-MM-DDTHH:MM>` then one line per member (started / running / skipped and
why) and the board rows changed. Commit WORKSPACE.md and RESUME_LOG.md by path in the workspace repo. Reply in at
most 8 lines: started, running, skipped, Needs user. Then stop; members message each other directly.
