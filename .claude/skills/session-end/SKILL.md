---
name: session-end
description: Lead only. The end-of-session routine - restart servers, run all checks, fix FAILs, spec-keeper, safe staging and secret scan, commit by path, push, metrics, goal progress, lead note, hand off. Use at the end of every lead session and when the context guard gives its soft warning.
---

# Session end

Run in order. Stop and ask the user if a step needs a decision from them.

1. **Restart servers** (CLAUDE.md, Commands) so checks run against current code.
2. **Run the full suite once, in the background**, through the machine lock so only one full suite runs at a time: `"C:/Python314/python.exe" "C:/Users/night/Pet Projects/Claude Setup/claude-code-setup/scripts/heavy_lock.py" -- <suite command>`, output to `workspace/checks-<HHMM>.log`. Read only the PASS/FAIL summary and the failing lines.
3. **Fix FAILs** by resuming the owning agent (not a new one), with the failing lines. Rerun only the failed checks. One round; what still fails is `Not done`.
4. **`spec-keeper`** (inline).
5. **Stage the agreed paths only**: `git add -- <paths>`. Never `git add -A` or `git add .`.
6. **Check what is staged**: `<python> <cco>/scripts/staged_check.py` (see CLAUDE.md, Commands). It fails on staged `.env`, venvs, `node_modules`, databases, logs, screenshots or `settings.local.json`, and on secret-looking added lines in the staged diff (password, secret or token assignments, bearer values, authorization headers, private key blocks, AWS access keys, pat_ and GitHub tokens). Unstage or fix; never bypass. A real false positive gets a trailing `staged-check: ok` comment.
7. **Commit by path**: `git commit -m "<message>" -- <paths>`.
8. **Push the working branch** (CLAUDE.md, Safety). Never the main branch, never force.
9. **Every 5th sprint: method review.** Proposals only, not changes. Each as: `change / metric / expected move`. Put them in the lead note; the user decides. Use the `method-improve` skill; accepted ones become entries in the method repo's EXPERIMENTS.md.
10. **Metrics block** for the lead note: run `"C:/Python314/python.exe" "C:/Users/night/Pet Projects/Claude Setup/claude-code-setup/scripts/session_metrics.py" --block` and paste its 3 lines (cost, peak context, spend above 150k; agents and errors; typed and peer messages, cache idle rewrites). Add one line of your own: `review findings <raised>/<confirmed>/<fixed> | checks <pass>/<fail> | guard warnings <soft/hard>`. If the script fails, write "metrics unavailable: <reason>" and go on.
11. **Goal progress** (`goal-setting` skill): one line, `Goal progress: <met>/<total>; <what moved, or "none">; next: <milestone>`. Tick a `docs/GOAL.md` criterion only after running its check this session. No GOAL.md, or still a draft: say so and put "sign off docs/GOAL.md" under Needs user first.
12. **Lead note** `docs/handoffs/<YYYY-MM-DD>-session-lead-<n>.md` (n = previous lead note's n + 1), at most 40 lines:
    ```
    Title: Sprint <N+1> - <next topic>
    # Sprint <N> lead note (<date>)
    ## Needs user first   (always first; plan Next so it does not depend on these)
    ## Done
    ## In flight
    ## Next
    ## Owed checks
    ## Checks: <summary>; commits <short hashes>
    ## Metrics
    Goal progress: <met>/<total>; <movement>; next: <milestone>
    ## Peers: <role> - <repo path>   (never by session name)
    ```
    The first line makes the next session's title when the note is pasted as its prompt.
13. **Archive the previous lead note** into `docs/handoffs/archive/`.
14. **Update the memory pointer**: the project memory entry that says where the newest lead note is.
15. **Hand off**: reply to the user with the lead note path, the commit hashes, and `Needs user first`.
