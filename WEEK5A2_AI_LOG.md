# EGN475 Week 5 Assignment 2 — Copilot AI Log

**Date:** 2026-11-29
**Tool:** Copilot SDK assistant in VS Code
**Repository:** <https://github.com/youneskouisaz-dot/egn475-cafe-kouis>

This log records the actual requests and work from this assignment interaction.
It does not claim that a human tester supplied feedback beyond the findings
reported by the user.

## Interaction 1 — Review the Week 4 findings

**User request:** “Review my Café Calle Ocho repository for EGN475 Week 5
Assignment 2: Iteration Log. Compare release v0.1 against the current main
branch.” The five findings supplied were:

1. Newly created menu items could not be added to the cart.
2. Unavailable menu items were hidden.
3. Order submission was disabled.
4. Kitchen tickets were static.
5. Cart removal removed the entire product quantity.

The request asked for addressed status, relevant commit hashes, remaining
usability issues, potential individually committed improvements, and no
fabricated human-tester feedback. It also explicitly prohibited modifying
files, creating commits, or publishing releases during that review.

**Copilot work:** Inspected the repository history, release tag, application
routes, templates, tests, and supplied Week 5 documents. Reported findings #1,
#3, and #4 as addressed by commits `983bd9d` and `b07f0f7`; found #2 still
filtered out by the menu query; and found that cart removal still removes the
whole line. Flagged that the checked-in records did not independently verify
human tester feedback.

## Interaction 2 — Implement and publish this iteration

**User request:** “Finish EGN475 Week 5 Assignment 2 with minimal additional
development.”

The requested steps were to implement Sold Out visibility with disabled
ordering; run tests; commit with the exact message
`Iteration: display sold-out items (feedback #2)` and push; reuse commits
`983bd9d` and `b07f0f7` as evidence; create an iteration log, a 150–250 word
reflection draft, and this AI log; prepare and publish release v0.2 with notes
referencing feedback numbers; and not fabricate evidence or reset the
database.

**Copilot work:** Changed the menu query to include unavailable rows, added a
Sold Out badge and disabled Add to cart controls on menu and item-detail pages,
and added regression tests. Updated the README and existing manual-test and
screenshot guides. `python -m unittest discover -s tests -v` passed **54
tests**; `git diff --check` passed. Created the requested iteration and
reflection documents, labelling the five findings as user-reported rather than
independently proven human feedback.

**Commit:** [bb6b1eb](https://github.com/youneskouisaz-dot/egn475-cafe-kouis/commit/bb6b1eb)
**Prior evidence:** [983bd9d](https://github.com/youneskouisaz-dot/egn475-cafe-kouis/commit/983bd9d), [b07f0f7](https://github.com/youneskouisaz-dot/egn475-cafe-kouis/commit/b07f0f7)

## Limits

No browser/manual test or screenshot was performed in this interaction. No live
database was reset or modified. This log was prepared before the requested
push and release operations; their result is reported separately after
completion.
