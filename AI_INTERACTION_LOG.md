# Copilot AI Interaction Log

**Date:** 2026-11-22
**Tool:** Copilot SDK assistant in VS Code
**Repository:** <https://github.com/youneskouisaz-dot/egn475-cafe-kouis>

## Actual assistance performed

1. Reviewed the repository state, relevant source files, Git differences, ignore rules, live SQLite database, and Week 4 draft documents.
2. Verified the live SQLite totals at the start of verification as 3 users, 11 menu items, 3 orders, and 6 order items. The live menu then contained the clearly labeled records `W4 Submission Verification A - Nov 22` (ID 10, 137 cents) and `W4 Submission Verification B - Nov 22` (ID 11, 249 cents).
3. Used local HTTP requests to verify `GET /menu`, `GET /menu/1`, and `GET /admin/menu/new` return the live database content and form. No existing record was modified during these checks.
4. Verified `GET /menu/999` returned HTTP 404 and a whitespace-only name submitted to `POST /admin/menu/new` returned HTTP 400.
5. Restarted the Flask development server and confirmed that menu item IDs 10 and 11 remained accessible from `/menu/10` and `/menu/11`. Final live counts observed during the restart check were 3 users, 12 menu items, 3 orders, and 6 order items; the extra live menu record was not created or removed by this current verification.
6. Ran `python -m unittest discover -s tests -v`: 22 tests ran and passed.
7. Confirmed `git check-ignore -v` identifies `instance/`, `*.sqlite`, and `*.backup` patterns. No database or backup file was staged.
8. Prepared and reviewed this assignment-answer and screenshot-checklist documentation.

## Actual work not performed

- No browser or screenshot test was performed.
- No live database record was deleted.
- No `init-db`, table reset, or database migration was run during this verification session.
- No live database direct-SQL insertion was used for the verification-item form records. Their presence was observed, but their original form submission is not newly claimed as a Copilot tool action in this session.

## Student responsibility

The student should review and personalize the assignment answers, disclose AI assistance according to course policy, and capture only their own authentic screenshot evidence.

---

## Week 6 implementation log

**Date:** 2026-12-07
**Tool:** Copilot SDK assistant in VS Code
**Repository:** <https://github.com/youneskouisaz-dot/egn475-cafe-kouis>

### Actual assistance performed

1. Inspected the Week 5 Flask routes, database schema and seed data, templates, styles, README, and Git history before making Week 6 changes.
2. Implemented the Week 6 database and configuration work: constrained user roles to `customer` or `staff`, generated a development staff password hash with Werkzeug scrypt during `init-db`, configured the requested `SECRET_KEY` environment fallback, and expanded Git ignores for environment files. The existing users table, order foreign key, menu seed data, and seeded orders were inspected and preserved.
3. Added registration, login, and logout routes and templates. Registration validates usernames and password length, stores generated password hashes, assigns new accounts the customer role, and handles duplicate usernames. Login checks hashes, uses a shared invalid-credentials message, and clears the session before setting the authenticated user ID. A request hook loads the user into `g.user`.
4. Added `login_required` and `staff_required` decorators and applied them to checkout, My Orders, the kitchen board, status updates, and staff menu-management routes. Linked new orders to the authenticated user and filtered My Orders by that user's ID. Staff can view all orders on the kitchen board; customers cannot see other users' orders through My Orders.
5. Updated role-based navigation and Pico CSS v2 styling, added a custom 404 template and handler, and improved mobile navigation/form/table behavior. The Pico CSS v2 CDN reference was already present when this work began.
6. Reviewed the Week 5 cart and checkout implementation and Git history. Restored Cart and Order navigation links, increment/decrement and remove controls in the cart, and the checkout link while reusing existing endpoints, server-side quantity validation, cart totals, authentication, user association, and kitchen status workflow. No simulated-payment implementation was found in the application source or inspected Git history, so none was added.
7. Updated README descriptions to match the authentication, authorization, ownership, and navigation changes.

### Files changed during this work

`.gitignore`, `README.md`, `app.py`, `db.py`, `schema.sql`, `static/style.css`, `templates/404.html`, `templates/admin_menu_new.html`, `templates/base.html`, `templates/cart.html`, `templates/edit_item.html`, `templates/login.html`, `templates/menu.html`, `templates/order_new.html`, `templates/orders.html`, and `templates/register.html`.

### Validation and work not performed

- Ran `git diff --check` during implementation and parsed Python and Jinja templates for syntax; those checks passed.
- Did not run automated tests, initialize/reset/migrate the database, or commit changes, as requested.
- Did not implement route protection beyond the specified Week 6 scope, payment processing, or any payment simulation absent from the existing project.
