# Café Calle Ocho — EGN475 Week 5 Final Summary

## Repository

GitHub: <https://github.com/youneskouisaz-dot/egn475-cafe-kouis>

## Week 5 Git commits

| Commit | Date | Summary |
|---|---|---|
| `493dce0` | 2026-11-29 | Add menu item edit route and prepopulated form |
| `891b534` | 2026-11-29 | Add shared server-side menu item validation |
| `aeba96b` | 2026-11-29 | Add safe POST-only menu item deletion |
| `983bd9d` | 2026-11-29 | Add order quantity validation and database-backed cart |
| `b07f0f7` | 2026-11-29 | Implement kitchen status workflow and complete order checkout |

These are the Week 5 commits currently present in the repository history.

## Implemented

- Menu item editing with prepopulated fields and parameterized database
  updates.
- Shared create/edit validation for names, categories, and Decimal prices,
  including the 80-character name limit.
- POST-only safe deletion: unreferenced items are deleted; items referenced by
  orders are made unavailable.
- SQLite-backed menu data, server-side cart quantity validation from 1 to 20,
  and a per-item cart cap.
- Database-backed kitchen board and order history with the
  `received → preparing → ready → picked up` workflow. Transitions are
  conditional and stale, skipped, backward, and terminal changes are rejected.
- Checkout that validates the customer name, cart quantities, and current item
  availability, writes order and line-item records, and redirects with an
  order-number confirmation.
- Flash messages in the shared base template and Post/Redirect/Get behavior
  for successful POST operations, including cart removal.

## Migration and database

Before migration, a separate backup was created at
`instance/cafe.before-week5-status-migration-20261129.sqlite`. The migration
`migrations/migrate_order_statuses.py` was run against `instance/cafe.sqlite`.
Both backup and migrated database passed SQLite's integrity check. Table
counts were preserved: 3 users, 13 menu items, 3 orders, and 6 order items.
Order statuses after migration were one each of `received`, `preparing`, and
`ready`. The database was not reset.

## Verification

- Automated suite: **53 tests passed** with
  `python -m unittest discover -s tests -v`.
- `git diff --check`: passed.
- The test suite verifies all valid status transitions, invalid/stale status
  submissions, order checkout validation, quantity limits, safe deletion, and
  shared flash rendering.

## Still to do manually

The eight checks in [WEEK5_MANUAL_TESTS.md](./WEEK5_MANUAL_TESTS.md) and four
screenshots in [WEEK5_SCREENSHOT_CHECKLIST.md](./WEEK5_SCREENSHOT_CHECKLIST.md)
are preparation guides only. Manual browser checks and screenshots have not
been performed or captured; perform them yourself before claiming those
results as assignment evidence.

The prototype has no authentication. To satisfy the existing schema,
submitted orders are associated with the first user row, while the entered
customer name is recorded separately.
