---
name: orchestrate
description: The front door for multi-repo efforts. Shows a clickable menu (Status, Resume, New feature, New effort, Change effort) so the user types one sentence at most, then does it from the workspace repo. Use when the user opens a session on the workspace repo, asks how an effort is going, or wants to start, change or resume one.
---

# Orchestrate

Run in a session opened on the workspace repo. `STATUS` = `"C:/Python314/python.exe" "C:/Users/night/Pet Projects/Claude Setup/claude-code-setup/scripts/workspace_status.py"`.
Efforts are the folders with a `WORKSPACE.md`. Only this skill and `workspace-resume` edit WORKSPACE.md.

## Menu
One AskUserQuestion call, up to 4 questions, 2-4 options each. First question: the action (Status, Resume, New
feature, Change effort; "New effort" via Other or when there is no effort yet). With several efforts, a second
question picks the effort. In autonomous mode, never ask: run Status for every effort and stop.

## Status
`STATUS status <effort>` per effort. Reply with its four parts only: done since / doing / waiting on you / next,
at most 12 lines, plus "Board updates to apply" if any (apply them to the Board and say so).

## Resume
Run the `workspace-resume` skill for the chosen effort.

## New feature
Ask (one call): which member owns it, what it needs (a board id, a member, the user, or nothing), and the item
text if the user has not typed it. Add one Board row: next unused `#`, item at most 2 lines, `Status: todo`,
`Live session: -`. A row that changes a contract also gets a row for the contract owner, listed in Needs.

## New effort
`STATUS new <workspace repo> <name>`. Then fill Members (folder, remote, branch, role, lead notes folder, mode)
and Contracts from what the user says and what the folders show (`git -C <folder> remote -v`, branch). Leave
`Status: draft`; show the Members, Contracts and first Board rows and ask for sign-off. Signed off: set
`Status: signed off <date>`. Run `STATUS check <effort>`.

## Change effort
Pause, finish or freeze (`Status:` / member `Mode` / `Freeze:` line), add or drop a member, or close Needs-user
items: "drop 4" -> `4. (dropped <date>) ...`, "seen" -> `(seen <date>)`. Numbers are never reused. Changing a
signed-off effort's members or contracts sets `Status: draft` until the user signs again.

## Every turn that changed something
Append a dated entry to `RESUME_LOG.md`, run `STATUS check <effort>`, and commit WORKSPACE.md and RESUME_LOG.md
by path: one commit per turn that answers the user. Keep WORKSPACE.md under ~7 KB; history goes to the log.
