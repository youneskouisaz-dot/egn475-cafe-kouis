import os
import sqlite3
from datetime import datetime
from decimal import Decimal, InvalidOperation
from functools import wraps

from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

import db

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev")
os.makedirs(app.instance_path, exist_ok=True)
app.config["DATABASE"] = os.path.join(app.instance_path, "cafe.sqlite")
db.init_app(app)


@app.errorhandler(404)
def page_not_found(error):
    return (
        render_template(
            "404.html",
            page_title="Page Not Found | Café Calle Ocho",
        ),
        404,
    )


MENU_CATEGORIES = (
    "Hot Drinks",
    "Cold Drinks",
    "Sandwiches",
    "Pastries",
    "Breakfast",
)

TODAY_MENU_IDS = (7, 8, 9)

NEXT_STATUS = {
    "received": "preparing",
    "preparing": "ready",
    "ready": "picked up",
    "picked up": None,
}


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.user is None:
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped_view


def staff_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.user is None or g.user["role"] != "staff":
            abort(403)
        return view(*args, **kwargs)

    return wrapped_view


@app.before_request
def load_logged_in_user():
    user_id = session.get("user_id")
    if user_id is None:
        g.user = None
        return

    g.user = db.get_db().execute(
        "SELECT id, username, role FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()


@app.route("/register", methods=("GET", "POST"))
def register():
    form_data = {"username": request.form.get("username", "")}
    errors = []

    if request.method == "POST":
        username = form_data["username"].strip()
        password = request.form.get("password", "")

        if not username:
            errors.append("Username is required.")
        elif len(username) > 80:
            errors.append("Username must be 80 characters or fewer.")
        if len(password) < 8:
            errors.append("Password must be at least 8 characters long.")

        if errors:
            return _render_registration_form(
                {"username": username}, errors=errors, status=400
            )

        database = db.get_db()
        try:
            database.execute(
                "INSERT INTO users (username, password_hash, role) "
                "VALUES (?, ?, ?)",
                (
                    username,
                    generate_password_hash(password, method="scrypt"),
                    "customer",
                ),
            )
            database.commit()
        except sqlite3.IntegrityError:
            database.rollback()
            return _render_registration_form(
                {"username": username},
                errors=["That username is taken."],
                status=400,
            )

        flash("Your account was created. You can now log in.")
        return redirect(url_for("login"))

    return _render_registration_form(form_data)


def _render_registration_form(form_data, errors=(), status=200):
    return (
        render_template(
            "register.html",
            page_title="Create Account | Café Calle Ocho",
            form_data=form_data,
            errors=errors,
        ),
        status,
    )


@app.route("/login", methods=("GET", "POST"))
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = db.get_db().execute(
            "SELECT id, password_hash FROM users WHERE username = ?",
            (username,),
        ).fetchone()

        try:
            password_matches = (
                user is not None
                and check_password_hash(user["password_hash"], password)
            )
        except ValueError:
            password_matches = False

        if not password_matches:
            error = "Invalid username or password."
        else:
            session.clear()
            session["user_id"] = user["id"]
            return redirect(url_for("home"))

    return render_template(
        "login.html",
        page_title="Log In | Café Calle Ocho",
        error=error,
    )


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))


@app.get("/")
def home():
    """Render the cafe landing page."""
    today_items = db.get_db().execute(
        "SELECT id, name, category, description, icon, price_cents "
        "FROM menu_items WHERE available = ? AND id IN (?, ?, ?) ORDER BY id",
        (1, *TODAY_MENU_IDS),
    ).fetchall()
    return render_template(
        "index.html",
        page_title="Home | Café Calle Ocho",
        today_items=today_items,
    )


@app.get("/about")
def about():
    """Render a page describing the prototype and its purpose."""
    return render_template("about.html", page_title="About | Café Calle Ocho")


@app.get("/kitchen")
@login_required
@staff_required
def kitchen():
    """Render database orders grouped by their preparation status."""
    orders_by_status = {status: [] for status in NEXT_STATUS}
    for order in _get_orders():
        orders_by_status.setdefault(order["status"], []).append(order)

    return render_template(
        "kitchen.html",
        page_title="Kitchen Board | Café Calle Ocho",
        orders_by_status=orders_by_status,
    )


@app.get("/orders")
@login_required
def orders():
    """Render the authenticated user's order history."""
    return render_template(
        "orders.html",
        page_title="My Orders | Café Calle Ocho",
        orders=_get_orders(g.user["id"]),
    )


@app.post("/orders/<int:order_id>/status")
@login_required
@staff_required
def update_order_status(order_id):
    database = db.get_db()
    order = database.execute(
        "SELECT status FROM orders WHERE id = ?",
        (order_id,),
    ).fetchone()
    if order is None:
        abort(404)

    next_status = NEXT_STATUS.get(order["status"])
    requested_status = request.form.get("next_status")
    if next_status is None or requested_status != next_status:
        flash("That status change is not allowed. Refresh the kitchen board and try again.")
        return redirect(url_for("kitchen"))

    cursor = database.execute(
        "UPDATE orders SET status = ? WHERE id = ? AND status = ?",
        (next_status, order_id, order["status"]),
    )
    if cursor.rowcount != 1:
        flash("This order was updated elsewhere. Refresh the kitchen board.")
        return redirect(url_for("kitchen"))

    database.commit()
    flash(f"Order #{order_id} updated to {next_status}.")
    return redirect(url_for("kitchen"))


def _get_orders(user_id=None):
    user_filter = "WHERE orders.user_id = ?" if user_id is not None else ""
    parameters = (user_id,) if user_id is not None else ()
    rows = db.get_db().execute(
        f"""
        SELECT orders.id, orders.customer_name, orders.status, orders.created_at,
               order_items.quantity, menu_items.name AS item_name,
               menu_items.price_cents AS item_price_cents
        FROM orders
        LEFT JOIN order_items ON order_items.order_id = orders.id
        LEFT JOIN menu_items ON menu_items.id = order_items.menu_item_id
        {user_filter}
        ORDER BY orders.created_at DESC, orders.id DESC, order_items.id
        """,
        parameters,
    ).fetchall()
    orders_by_id = {}

    for row in rows:
        order = orders_by_id.get(row["id"])
        if order is None:
            created_at = datetime.fromisoformat(row["created_at"])
            order_time = created_at.strftime("%I:%M %p").lstrip("0")
            order = {
                "id": row["id"],
                "customer_name": row["customer_name"],
                "status": row["status"],
                "next_status": NEXT_STATUS.get(row["status"]),
                "order_date": (
                    f"{created_at.strftime('%b')} {created_at.day}, "
                    f"{created_at.year} · {order_time}"
                ),
                "order_time": order_time,
                "items": [],
                "total_cents": 0,
            }
            orders_by_id[row["id"]] = order

        if row["quantity"] is not None:
            item_price_cents = row["item_price_cents"] or 0
            order["items"].append(
                {
                    "name": row["item_name"] or "Unavailable menu item",
                    "quantity": row["quantity"],
                    "price_cents": item_price_cents,
                }
            )
            order["total_cents"] += item_price_cents * row["quantity"]

    return list(orders_by_id.values())


@app.route("/order/new", methods=("GET", "POST"))
@login_required
def order_new():
    """Render the cart and submit an order after validating it server-side."""
    if request.method == "GET":
        form_data = {"customer_name": g.user["username"]}
        return _render_order_form(form_data)

    form_data = {"customer_name": request.form.get("customer_name", "")}
    customer_name = form_data["customer_name"].strip()
    errors = []
    if not customer_name:
        errors.append("Enter your name before placing the order.")

    stored_cart = session.get("cart", {})
    if not isinstance(stored_cart, dict):
        stored_cart = {}
    if not stored_cart:
        errors.append("Add at least one available menu item before placing the order.")

    cart_quantities = {}
    for item_key, quantity in stored_cart.items():
        try:
            item_id = int(item_key)
        except (TypeError, ValueError):
            item_id = 0
        if item_id <= 0 or str(item_id) != item_key:
            errors.append("Your cart contains an invalid menu item.")
            continue
        if type(quantity) is not int or not 1 <= quantity <= 20:
            errors.append("Cart quantities must be whole numbers from 1 to 20.")
            continue
        cart_quantities[item_id] = quantity

    if errors:
        return _render_order_form(form_data, errors=errors, status=400)

    database = db.get_db()
    database.execute("BEGIN IMMEDIATE")
    current_items = database.execute(
        "SELECT id, name, price_cents, available FROM menu_items"
    ).fetchall()
    items_by_id = {item["id"]: item for item in current_items}
    for item_id in cart_quantities:
        item = items_by_id.get(item_id)
        if item is None or not item["available"]:
            item_name = item["name"] if item is not None else f"Menu item #{item_id}"
            errors.append(
                f"{item_name} is no longer available. Remove it from your cart before placing the order."
            )

    if errors:
        database.rollback()
        return _render_order_form(form_data, errors=errors, status=400)

    order_cursor = database.execute(
        "INSERT INTO orders (user_id, customer_name, status) VALUES (?, ?, ?)",
        (g.user["id"], customer_name, "received"),
    )
    order_id = order_cursor.lastrowid
    database.executemany(
        "INSERT INTO order_items (order_id, menu_item_id, quantity) "
        "VALUES (?, ?, ?)",
        [
            (order_id, item_id, quantity)
            for item_id, quantity in cart_quantities.items()
        ],
    )
    database.commit()
    session["cart"] = {}
    flash(f"Order #{order_id} placed successfully.")
    return redirect(url_for("orders"))


def _render_order_form(form_data, errors=(), status=200):
    rows = _get_available_menu_items()
    cart_quantities = _clean_cart_quantities(rows)
    cart_items = [
        {
            **dict(item),
            "quantity": cart_quantities[str(item["id"])],
            "line_total_cents": (
                item["price_cents"] * cart_quantities[str(item["id"])]
            ),
        }
        for item in rows
        if str(item["id"]) in cart_quantities
    ]
    cart_total_cents = sum(item["line_total_cents"] for item in cart_items)

    return (
        render_template(
            "order_new.html",
            page_title="Start an Order | Café Calle Ocho",
            form_data=form_data,
            errors=errors,
            cart_items=cart_items,
            cart_total_cents=cart_total_cents,
        ),
        status,
    )


@app.get("/menu")
def menu():
    """Render menu items from the database, including sold-out items."""
    rows = db.get_db().execute(
        "SELECT id, name, category, description, icon, price_cents, available "
        "FROM menu_items ORDER BY name",
    ).fetchall()

    return render_template(
        "menu.html",
        page_title="Menu | Café Calle Ocho",
        items=rows,
    )


@app.get("/menu/<int:item_id>")
def item_detail(item_id):
    """Render a database menu item or return not found."""
    row = db.get_db().execute(
        "SELECT id, name, category, description, icon, price_cents, available "
        "FROM menu_items WHERE id = ?",
        (item_id,),
    ).fetchone()
    if row is None:
        abort(404)

    return render_template(
        "item.html",
        page_title=f"{row['name']} | Café Calle Ocho",
        item=row,
    )


@app.route("/admin/menu/new", methods=("GET", "POST"))
@login_required
@staff_required
def admin_menu_new():
    if request.method == "GET":
        return _render_admin_menu_form({})

    errors = validate_item(request.form)
    if errors:
        return _render_admin_menu_form(request.form, errors), 400

    name = request.form.get("name", "").strip()
    category = request.form.get("category", "").strip()
    description = request.form.get("description", "").strip()
    icon = request.form.get("icon", "").strip()
    price_cents = _price_to_cents(request.form.get("price", ""))

    database = db.get_db()
    database.execute(
        "INSERT INTO menu_items "
        "(name, category, description, icon, price_cents) "
        "VALUES (?, ?, ?, ?, ?)",
        (name, category, description, icon, price_cents),
    )
    database.commit()

    flash(f"{name} added to the menu.")
    return redirect(url_for("menu"))


@app.route("/items/<int:item_id>/edit", methods=("GET", "POST"))
@login_required
@staff_required
def edit_item(item_id):
    database = db.get_db()
    item = database.execute(
        "SELECT id, name, category, description, icon, price_cents "
        "FROM menu_items WHERE id = ?",
        (item_id,),
    ).fetchone()
    if item is None:
        abort(404)

    if request.method == "GET":
        form_data = {
            "name": item["name"],
            "category": item["category"],
            "description": item["description"],
            "icon": item["icon"],
            "price": f"{item['price_cents'] // 100}.{item['price_cents'] % 100:02d}",
        }
        return _render_edit_item_form(item_id, form_data)

    errors = validate_item(request.form)
    if errors:
        return _render_edit_item_form(item_id, request.form, errors), 400

    name = request.form.get("name", "").strip()
    category = request.form.get("category", "").strip()
    description = request.form.get("description", "").strip()
    icon = request.form.get("icon", "").strip()
    price_cents = _price_to_cents(request.form.get("price", ""))

    database.execute(
        "UPDATE menu_items SET name = ?, category = ?, description = ?, "
        "icon = ?, price_cents = ? WHERE id = ?",
        (name, category, description, icon, price_cents, item_id),
    )
    database.commit()

    flash(f"{name} updated.")
    return redirect(url_for("menu"))


@app.post("/items/<int:item_id>/delete")
@login_required
@staff_required
def delete_item(item_id):
    database = db.get_db()
    item = database.execute(
        "SELECT id, name FROM menu_items WHERE id = ?",
        (item_id,),
    ).fetchone()
    if item is None:
        abort(404)

    order_reference = database.execute(
        "SELECT 1 FROM order_items WHERE menu_item_id = ? LIMIT 1",
        (item_id,),
    ).fetchone()
    if order_reference is not None:
        database.execute(
            "UPDATE menu_items SET available = ? WHERE id = ?",
            (0, item_id),
        )
        database.commit()
        flash(f"{item['name']} is no longer available because it appears in order history.")
    else:
        database.execute(
            "DELETE FROM menu_items WHERE id = ?",
            (item_id,),
        )
        database.commit()
        flash(f"{item['name']} deleted from the menu.")

    return redirect(url_for("menu"))


def validate_item(form):
    errors = []
    name = form.get("name", "").strip()
    category = form.get("category", "").strip()

    if not name:
        errors.append("Menu item name is required.")
    elif len(name) > 80:
        errors.append("Menu item name must be 80 characters or fewer.")

    if category not in MENU_CATEGORIES:
        errors.append("Choose a valid menu item category.")

    try:
        price_cents = _price_to_cents(form.get("price", ""))
    except ValueError as error:
        errors.append(str(error))
    else:
        if price_cents == 0:
            errors.append("Price must be greater than $0.")
        elif price_cents > 5000:
            errors.append("Price must be no more than $50.")

    return errors


def _render_admin_menu_form(form_data, errors=()):
    return render_template(
        "admin_menu_new.html",
        page_title="Add Menu Item | Café Calle Ocho",
        form_data=form_data,
        errors=errors,
        categories=MENU_CATEGORIES,
    )


def _render_edit_item_form(item_id, form_data, errors=()):
    return render_template(
        "edit_item.html",
        page_title="Edit Menu Item | Café Calle Ocho",
        item_id=item_id,
        form_data=form_data,
        errors=errors,
        categories=MENU_CATEGORIES,
    )


def _price_to_cents(value):
    try:
        price = Decimal(value.strip())
    except InvalidOperation as error:
        raise ValueError("Enter a valid price with up to two decimal places.") from error

    if not price.is_finite():
        raise ValueError("Price must be a finite amount.")
    if price < 0:
        raise ValueError("Price must be a nonnegative amount.")
    if price > Decimal(2**63 - 1) / Decimal(100):
        raise ValueError("Price is too large.")

    _, digits, exponent = price.as_tuple()
    if price.is_zero():
        return 0

    while digits[-1] == 0:
        digits = digits[:-1]
        exponent += 1
    if exponent < -2:
        raise ValueError("Price must have no more than two decimal places.")

    coefficient = int("".join(str(digit) for digit in digits))
    return coefficient * 10 ** (exponent + 2)


@app.get("/cart")
def cart():
    """Render the current session's shopping cart."""
    items = _get_available_menu_items()
    cart_quantities = _clean_cart_quantities(items)
    cart_items = []
    for item in items:
        quantity = cart_quantities.get(str(item["id"]))
        if quantity is not None:
            cart_items.append({**dict(item), "quantity": quantity})

    total_cents = sum(item["price_cents"] * item["quantity"] for item in cart_items)
    return render_template(
        "cart.html",
        page_title="Your Cart | Café Calle Ocho",
        cart_items=cart_items,
        total_cents=total_cents,
    )


@app.post("/cart/add/<int:item_id>")
def cart_add(item_id):
    """Add a validated quantity of an available menu item to the cart."""
    items = _get_available_menu_items()
    cart_quantities = _clean_cart_quantities(items)
    item = db.get_db().execute(
        "SELECT id, name FROM menu_items WHERE id = ? AND available = ?",
        (item_id, 1),
    ).fetchone()
    if item is None:
        abort(404)

    quantity = _parse_order_quantity(request.form.get("quantity"))
    if quantity is None:
        flash("Enter a whole-number quantity from 1 to 20.")
        return _redirect_after_cart_add(item_id, request.form.get("return_to"))

    item_key = str(item_id)
    new_quantity = cart_quantities.get(item_key, 0) + quantity
    if new_quantity > 20:
        flash("You can add no more than 20 units of an item to your cart.")
        return _redirect_after_cart_add(item_id, request.form.get("return_to"))

    cart_quantities[item_key] = new_quantity
    session["cart"] = cart_quantities
    flash(f"{item['name']} added to your cart.")

    return _redirect_after_cart_add(item_id, request.form.get("return_to"))


def _redirect_after_cart_add(item_id, return_to):
    if return_to == "home":
        return redirect(url_for("home", _anchor="menu"))
    if return_to == "item_detail":
        return redirect(url_for("item_detail", item_id=item_id))
    if return_to == "cart":
        return redirect(url_for("cart"))
    return redirect(url_for("menu"))


@app.post("/cart/remove/<int:item_id>")
def cart_remove(item_id):
    """Decrease a cart quantity or remove its item entirely."""
    cart_quantities = _clean_cart_quantities(_get_available_menu_items())
    item_key = str(item_id)
    if request.form.get("action") == "decrease":
        quantity = cart_quantities.get(item_key)
        if quantity is not None and quantity > 1:
            cart_quantities[item_key] = quantity - 1
            flash("Item quantity decreased.")
        elif quantity is not None:
            cart_quantities.pop(item_key)
            flash("Item removed from your cart.")
    elif item_key in cart_quantities:
        cart_quantities.pop(item_key)
        flash("Item removed from your cart.")

    session["cart"] = cart_quantities
    return redirect(url_for("cart"))


@app.context_processor
def cart_count():
    """Expose the total number of items to the shared navigation."""
    cart_quantities = _clean_cart_quantities(_get_available_menu_items())
    return {"cart_count": sum(cart_quantities.values())}


def _get_available_menu_items():
    return db.get_db().execute(
        "SELECT id, name, category, description, icon, price_cents "
        "FROM menu_items WHERE available = ? ORDER BY id",
        (1,),
    ).fetchall()


def _clean_cart_quantities(available_items):
    stored_quantities = session.get("cart", {})
    if not isinstance(stored_quantities, dict):
        stored_quantities = {}

    available_ids = {str(item["id"]) for item in available_items}
    cart_quantities = {
        item_id: quantity
        for item_id, quantity in stored_quantities.items()
        if item_id in available_ids
        and type(quantity) is int
        and 1 <= quantity <= 20
    }
    session["cart"] = cart_quantities
    return cart_quantities


def _parse_order_quantity(value):
    if not isinstance(value, str):
        return None

    value = value.strip()
    if not value or not value.isascii() or not value.isdecimal():
        return None

    try:
        quantity = int(value)
    except ValueError:
        return None
    return quantity if 1 <= quantity <= 20 else None


if __name__ == "__main__":
    app.run(debug=True)
