# Week 5 Manual Test Guide

These are instructions and expected results for eight manual checks. They have
not been executed as part of this guide, and no screenshots or manual results
are claimed.

## Preparation

1. Install the project requirements and start the Flask app locally:

   ```sh
   python -m pip install -r requirements.txt
   python app.py
   ```

2. Use the local educational database only. Do not run `flask init-db` against
   an existing database; it resets the tables. If an existing database has not
   had the order-status migration applied, make a separate backup first and
   follow the migration instructions in `README.md`.
3. Keep test menu items uniquely named (for example, `W5 Manual <date-time>`).
   Do not modify or disable seeded menu items for these checks. A test item
   referenced by an order is intentionally retained as unavailable so its
   order history remains intact.
4. Open the app at <http://127.0.0.1:5000/>.

## Eight checks

### 1. Database-backed menu and sold-out visibility

**Reproduce:** Open `/menu`. Confirm an available item appears with its name,
price, and ordering control. If a menu item is unavailable, confirm it remains
visible with a Sold Out badge. Open its detail page and confirm ordering is
disabled there too.

**Expected:** Menu content and item details come from SQLite. Unavailable items
remain visible with a Sold Out badge, and cannot be ordered from the list or
detail page.

### 2. Shared create/edit validation

**Reproduce:** Open `/admin/menu/new` and submit whitespace for the name, an
invalid category, and a price of `0`, `50.01`, or nonnumeric text. Repeat from
an item's Edit link using an 81-character name or an invalid price. If browser
constraints block a value, disable the relevant HTML constraint in Developer
Tools before submitting.

**Expected:** The server rejects the invalid submission, explains each error,
and preserves the submitted values. Valid categories and prices greater than
`$0` and no greater than `$50` are accepted.

### 3. Safe deletion of an unreferenced item

**Reproduce:** Add a uniquely named temporary menu item using the staff form.
Before adding it to any order, use its Delete button and accept the
confirmation dialog.

**Expected:** The POST redirects to `/menu`, shows a deletion message, and the
item is permanently removed. Its delete URL does not delete anything on GET.

### 4. Server-side order quantity validation

**Reproduce:** Add an available item to the cart. In the browser's Developer
Tools, change the add-to-cart form to submit `0`, `-1`, `1.5`, nonnumeric text,
`21`, or a missing quantity. For example, remove the quantity input's
`min`/`max`/`type` constraints before submitting.

**Expected:** The server accepts only whole numbers from 1 through 20, redirects
after each POST, and rejects invalid quantities without changing existing
valid cart contents.

### 5. Per-item cap, stale cart cleanup, and cart-removal PRG

**Reproduce:** Add 20 units of one item, then try adding one more. Remove an
item using the cart's Remove button. To check stale-item cleanup, place a test
item in the cart and then make it unavailable before revisiting the cart.

**Expected:** The cart never exceeds 20 units per item. The removal POST
redirects to `/cart`, shows its flash message once, and a later refresh does
not repeat the message. Unavailable/deleted items are removed when the cart is
read.

### 6. Checkout validation and successful submission

**Reproduce:** On `/order/new` with an empty cart, use Developer Tools to
remove the submit button's `disabled` attribute and submit a customer name.
Then add an item and submit a blank customer name (remove the HTML `required`
constraint if needed). Finally enter a customer name and place the order. Keep
the resulting order number for check 7.

**Expected:** Empty carts and blank names are rejected server-side; the name
and valid cart contents remain available to correct the submission. A valid
submission creates an order and line items, clears the cart, redirects to
order history, and displays a unique order-number confirmation.

### 7. Reject an item that becomes unavailable before checkout

**Reproduce:** Use an item included in the order from check 6; it now has an
order reference. Add it to the cart again and open `/order/new` in one tab.
In another tab, use that item's Delete button. Return to the checkout tab and
submit the order.

**Expected:** Because the item is referenced by order history, it is marked
unavailable rather than deleted. Checkout creates no new order, identifies
the unavailable item, and retains any other valid cart items.

### 8. Complete kitchen workflow and order history

**Reproduce:** Open `/kitchen` and find the order number from check 6. Use its
single next-status button in sequence: **received → preparing → ready → picked
up**. Visit `/orders` after the transitions. Refresh the kitchen board after
the final transition.

**Expected:** Each successful POST redirects to the board and its flash
message appears once. Order history shows the same status. The picked-up
ticket has no further transition button. A GET request to a status URL returns
405, and a stale/repeated submission does not advance the order again.
