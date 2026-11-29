import os
import secrets
from decimal import Decimal, InvalidOperation

from flask import Flask, abort, flash, redirect, render_template, request, session, url_for

import db

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
os.makedirs(app.instance_path, exist_ok=True)
app.config["DATABASE"] = os.path.join(app.instance_path, "cafe.sqlite")
db.init_app(app)

MENU_CATEGORIES = (
    "Hot Drinks",
    "Cold Drinks",
    "Sandwiches",
    "Pastries",
    "Breakfast",
)

TODAY_MENU_IDS = (7, 8, 9)

SAMPLE_KITCHEN_ORDERS = [
    {
        "id": 1043,
        "customer_name": "Sofia M.",
        "items": [
            {"name": "Guava Pastry", "quantity": 2},
            {"name": "Café con Leche", "quantity": 1},
        ],
        "status": "Pending",
        "order_time": "1:28 PM",
    },
    {
        "id": 1042,
        "customer_name": "Mateo R.",
        "items": [
            {"name": "Cuban Sandwich", "quantity": 1},
            {"name": "Cortadito", "quantity": 2},
        ],
        "status": "Preparing",
        "order_time": "1:24 PM",
    },
    {
        "id": 1041,
        "customer_name": "Lucia P.",
        "items": [
            {"name": "Medianoche Sandwich", "quantity": 1},
            {"name": "Citrus Sparkler", "quantity": 1},
        ],
        "status": "Ready",
        "order_time": "1:10 PM",
    },
]

KITCHEN_STATUSES = ("Pending", "Preparing", "Ready")

SAMPLE_ORDER_HISTORY = [
    {
        "id": 1042,
        "customer_name": "Elena Garcia",
        "order_date": "Nov 14, 2026 · 1:24 PM",
        "items": [
            {"name": "Café con Leche", "quantity": 1, "price_cents": 350},
            {"name": "Cuban Sandwich", "quantity": 1, "price_cents": 850},
        ],
        "total_cents": 1200,
        "status": "Preparing",
    },
    {
        "id": 1041,
        "customer_name": "Marcus Lee",
        "order_date": "Nov 14, 2026 · 12:10 PM",
        "items": [
            {"name": "Guava Pastry", "quantity": 1, "price_cents": 300},
            {"name": "Cortadito", "quantity": 2, "price_cents": 275},
        ],
        "total_cents": 850,
        "status": "Ready",
    },
    {
        "id": 1040,
        "customer_name": "Isabella Cruz",
        "order_date": "Nov 13, 2026 · 4:30 PM",
        "items": [
            {"name": "Cortadito", "quantity": 1, "price_cents": 275},
            {"name": "Cuban Sandwich", "quantity": 1, "price_cents": 850},
        ],
        "total_cents": 1125,
        "status": "Completed",
    },
]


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
def kitchen():
    """Render the display-only sample kitchen board."""
    orders_by_status = {
        status: [
            order
            for order in SAMPLE_KITCHEN_ORDERS
            if order["status"] == status
        ]
        for status in KITCHEN_STATUSES
    }
    return render_template(
        "kitchen.html",
        page_title="Kitchen Board | Café Calle Ocho",
        orders_by_status=orders_by_status,
    )


@app.get("/orders")
def orders():
    """Render the static sample order history."""
    return render_template(
        "orders.html",
        page_title="Order History | Café Calle Ocho",
        orders=SAMPLE_ORDER_HISTORY,
    )


@app.get("/order/new")
def order_new():
    """Render a display-only prototype order form."""
    rows = _get_available_menu_items()
    cart_quantities = _clean_cart_quantities(rows)
    items = [
        {
            **dict(item),
            "cart_quantity": cart_quantities.get(str(item["id"]), 0),
            "line_total_cents": (
                item["price_cents"] * cart_quantities.get(str(item["id"]), 0)
            ),
        }
        for item in rows
    ]
    cart_items = [item for item in items if item["cart_quantity"] > 0]
    cart_total_cents = sum(item["line_total_cents"] for item in cart_items)

    return render_template(
        "order_new.html",
        page_title="Start an Order | Café Calle Ocho",
        items=items,
        cart_items=cart_items,
        cart_total_cents=cart_total_cents,
    )


@app.get("/menu")
def menu():
    """Render available menu items from the database."""
    rows = db.get_db().execute(
        "SELECT id, name, category, description, icon, price_cents, available "
        "FROM menu_items WHERE available = ? ORDER BY name",
        (1,),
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
    return redirect(url_for("menu"))


@app.post("/cart/remove/<int:item_id>")
def cart_remove(item_id):
    """Remove a menu item from the current session's cart."""
    cart_quantities = session.get("cart", {})
    cart_quantities.pop(str(item_id), None)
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
