# EGN475 Week 5 Assignment Answers

## 1. Why redirect after a successful form submission?

After a successful form submission, I redirect to another page instead of
rendering that page immediately. This follows the
Post/Redirect/Get pattern: the browser sends a POST, Flask saves the change,
then sends a redirect and the browser loads the result page with a GET.

For example, after I place an order, the app saves the order and its line
items, clears the cart, flashes the order number, and redirects to order
history. If I refresh that page, the browser repeats the GET, not the order
submission POST. This helps prevent accidentally creating the same order again
just because the page was refreshed. The same pattern is used for successful
menu changes, cart additions/removals, and kitchen status changes.

## 2. Why must deletion use POST instead of GET?

GET is meant to retrieve a page or resource, not change data. A GET request
can happen without the user intentionally submitting a form: for example, a
browser, link preview, or search crawler might request a URL. If deletion were
triggered by GET, simply opening or automatically visiting a delete URL could
remove a menu item.

My delete endpoint is POST-only and the menu uses a POST form with a
confirmation dialog. An accidental `GET /items/7/delete` returns HTTP 405
instead of deleting item 7. Items referenced in order history are marked
unavailable rather than permanently removed, preserving those orders.

## 3. What additional validation rule did I implement?

I added a maximum length of 80 characters for a menu item name. The shared
server-side `validate_item(form)` function trims the submitted name and rejects
it if it is empty or longer than 80 characters. For example, an 81-character
name is rejected, and the form shows an error while preserving the submitted
value so it can be corrected.

The limit keeps menu names reasonably concise for the menu list, item forms,
cart, and kitchen tickets. The HTML input also has `maxlength="80"`, but the
server checks it too, so the rule still applies if a request bypasses browser
validation.

## 4. Example of Copilot-generated code changed this week

The first create/edit implementation checked the name, category, and price in
each route separately. The routes both had branches equivalent to:

```python
if not name:
    flash("Menu item name is required.")
    return _render_admin_menu_form(request.form), 400

try:
    price_cents = _price_to_cents(request.form.get("price", ""))
except ValueError as error:
    flash(str(error))
    return _render_admin_menu_form(request.form), 400
```

I changed that approach to one reusable validator used by both routes:

```python
errors = validate_item(request.form)
if errors:
    return _render_admin_menu_form(request.form, errors), 400
```

`validate_item(form)` now checks the trimmed name and 80-character limit,
allowed category, and Decimal-based price rules, and returns a list of errors.
The edit route uses the same function and preserves its form values as well.
This change avoids duplicated rules that could become inconsistent and gives
both forms the same validation behavior.

I am not claiming any personal experience with Interactive 5A; this answer
describes the redirect behavior in the application.
