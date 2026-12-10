---
name: design-review
description: Lead only. Screenshot the key UI states, check them yourself, then one design-reviewer pass, one fix round and one re-review; general findings become design-guide additions. Use after any visible UI change.
---

# Design review

1. **Seed data through the API**, not by clicking: realistic data (real-length names, many rows, odd characters). Keep the seeding commands in the brief so they can be rerun.
2. **Screenshot the key states** of the changed screens into `workspace/shots/<feature>/`:
   - realistic data
   - empty
   - error
   - narrow (~375 px wide)
3. **Look at every screenshot yourself first.** Reshoot any that are blank, half-loaded, or show the wrong state. Do not send a bad shot to the reviewer.
4. **Review.** Spawn `design-reviewer` with the feature, the screenshot paths and the state each shows.
5. **Confirm, then one fix round.** Check the top finding in the shot yourself. Resume the owning `worker` with confirmed findings only.
6. **One re-review.** Reshoot the affected states; resume the design-reviewer on those only.
7. **Guide additions.** Add the reviewer's general "Guide additions" (not one-off fixes) to `docs/design-guide.md` under `## Guide additions`, dated.

Report: findings, fixed, open, guide lines added.
