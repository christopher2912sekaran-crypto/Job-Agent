---
name: feature-review
description: Lead only. Wraps a feature built by agents - snapshot or base commit before they start, then one reviewer on the whole diff, one fix round per owning agent, one re-review of the fixes. Use when starting and when finishing any multi-agent feature.
---

# Feature review

## Before agents start
1. `git status --porcelain`.
   - Tree clean: note the base commit, `git rev-parse HEAD`.
   - Tree dirty: snapshot the files the feature will touch, plus any already-modified files, to `workspace/snap-<feature>-<HHMM>/` (keep relative paths). Note the folder.
2. Write down the file owners: which agent owns which files.

## After all agents finish
3. **One review of the whole diff.** Spawn one `reviewer` with: the feature's goal, the base commit or snapshot folder, the owners list, the D-ids that apply, and the files touched. Use the strongest model if the diff touches auth, identity, external submits or regex.
4. **Confirm before relaying.** Open the code at the top finding yourself and check it is real. Drop findings you cannot confirm and say why.
5. **Severity gate, then one fix round per owning agent.** Fix high findings; medium only if it blocks the flow; batch lows into one final round. Resume the agent that owns each file (send it a message; do not spawn a new one; above ~120k context spawn a fresh one with its note path) with its confirmed findings only. Each ends with its handoff.
6. **One re-review of the fixes only.** Resume the same reviewer (or spawn one) with the fix diff. Anything still open goes to the lead note as `Not done`, not into a second fix round, unless it is high severity.

Report: findings raised, confirmed, fixed, left open.
