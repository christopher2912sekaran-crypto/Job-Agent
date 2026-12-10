---
name: goal-setting
description: Write or revise a project's docs/GOAL.md with the user - outcome, 3-7 checkable done criteria, milestones, scope, constraints, open questions - and get it signed off. Use when a project has no GOAL.md, when GOAL.md is still a template or draft, or when the user wants to change the goal.
---

# Goal setting

The goal tells every session what "finished" means, so the handoff chain knows when to stop.

## Writing it

1. **Read what exists**: `docs/GOAL.md` (template at `C:/Users/night/Pet Projects/Claude Setup/claude-code-setup/templates/docs/GOAL.md`), the README,
   `docs/inventory.md` and the newest lead note. Do not start from a blank page when the project already says
   what it is for.
2. **Outcome**: one or two sentences on what should be true afterwards, for whom. Not a task list.
3. **Done when**: 3 to 7 criteria. Each one:
   - says a result, not an activity ("search answers in under 1 s", not "optimise search");
   - names its check: `checked by: <command>`, a command a session can run (a test, a script, a curl, a
     metrics line). "Checked by: the user looks at X" is allowed only when nothing else can judge it;
   - names a target: a number or a plain pass/fail.
   A criterion you cannot check is a wish: rewrite it or move it to Questions.
4. **Milestones**: which sprint should meet which criterion. Rough is fine.
5. **Not in scope**, **Constraints** (time, money, stack, platforms, what must not break), **Questions for the
   user** (anything that changes a criterion).
6. **Sign-off**: show the user the Outcome and Done when, and ask them to answer the Questions. When they agree,
   set `Status: signed off <YYYY-MM-DD>`. In autonomous mode, do not sign off for the user: leave
   `Status: draft`, put "sign off docs/GOAL.md" under Needs user first, and keep working toward the draft.

## Using it (every session)

- Read only `Done when` and `Milestones`.
- Tick a criterion (`- [x]`) only after running its check in this session and seeing the target met. Untick
  one whose check now fails.
- At session end, write one line in the lead note:
  `Goal progress: <met>/<total>; <what moved, or "none">; next: <milestone>`.
- Changing Outcome or Done when after sign-off needs the user: set `Status: draft` again and ask.
- Signed off with no `- [ ]` left: the goal is met. Say so in the lead note; the handoff chain stops.
