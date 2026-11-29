# EGN475 Week 5 Assignment 2 — Iteration Log

## Evidence and scope

The five Week 4 findings below are reproduced from the user's description of
the documented self-testing and Copilot-assisted findings. The checked-in
[AI interaction log](./AI_INTERACTION_LOG.md) documents earlier verification,
but does not enumerate these five findings or provide raw human-tester notes.
They are therefore recorded as **reported findings**, not independently
verified statements from a human tester. The code observations and automated
test results below are repository evidence. No manual browser test or
screenshot is claimed.

The comparison starts at release [v0.1](https://github.com/youneskouisaz-dot/egn475-cafe-kouis/releases/tag/v0.1)
and uses [main before this iteration](https://github.com/youneskouisaz-dot/egn475-cafe-kouis/commit/b07f0f7)
as the prior implementation baseline.

## Findings, decisions, and changes

| # | Reported Week 4 finding | Baseline observation and decision | Change and evidence |
|---|---|---|---|
| 1 | Newly created menu items could not be added to the cart. | The earlier sample-backed cart was replaced with database-backed menu/cart handling. | **Addressed earlier:** [983bd9d](https://github.com/youneskouisaz-dot/egn475-cafe-kouis/commit/983bd9d) reads current menu items from SQLite and supports adding available items. Reused as evidence; no new change in this iteration. |
| 2 | Unavailable menu items were hidden. | Before this iteration, `/menu` selected only rows where `available = 1`, so sold-out items were absent. Showing their status helps customers understand availability; ordering must remain unavailable. | **Addressed in this iteration:** the menu lists all database items, marks unavailable ones Sold Out, and disables ordering on both the list and item detail page. Automated coverage was added. Commit: [bb6b1eb](https://github.com/youneskouisaz-dot/egn475-cafe-kouis/commit/bb6b1eb). |
| 3 | Order submission was disabled. | Checkout had already replaced the display-only form and writes orders after server-side validation. | **Addressed earlier:** [b07f0f7](https://github.com/youneskouisaz-dot/egn475-cafe-kouis/commit/b07f0f7) implements checkout. Reused as evidence; no new change in this iteration. |
| 4 | Kitchen tickets were static. | The kitchen board and order history had already moved to database-backed records and status transitions. | **Addressed earlier:** [b07f0f7](https://github.com/youneskouisaz-dot/egn475-cafe-kouis/commit/b07f0f7) implements the workflow. Reused as evidence; no new change in this iteration. |
| 5 | Cart removal removed the entire product quantity. | The current Remove action still removes the cart line; the earlier change added redirect-after-POST behavior, not decrement-one behavior. | **Not changed:** if the reported expectation is to remove one unit at a time, this remains a follow-up improvement. No fix is claimed. |

## Iteration decision

This iteration addresses finding #2 with a small presentation/query change:
include unavailable rows in the menu query, display an accessible Sold Out
badge, and disable Add to cart on the menu and detail pages. The existing
server-side cart route still rejects unavailable items. The manual test guide,
screenshot checklist, and README were updated to reflect the behavior.

## Verification

- `python -m unittest discover -s tests -v`: **54 tests passed**.
- `git diff --check`: passed.
- No live database was reset or modified for this change.
- Manual browser testing and screenshots remain unperformed.
