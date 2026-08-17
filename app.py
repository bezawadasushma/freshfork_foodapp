"""
FreshFork - Online Food Ordering System
Flask + SQLite backend, HTML/CSS/JS frontend.

Run:
    pip install -r requirements.txt
    python app.py
Then open http://127.0.0.1:5000
"""

import os
import sqlite3
import uuid
from datetime import datetime

from flask import (
    Flask, render_template, request, redirect,
    url_for, session, jsonify, flash, g
)

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "foodapp.db")

app = Flask(__name__)
app.secret_key = "change-this-secret-key-in-production"


# ---------------------------------------------------------------------------
# Database helpers
# ---------------------------------------------------------------------------

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create tables and seed sample menu data if the DB is empty."""
    db = sqlite3.connect(DB_PATH)
    db.execute("""
        CREATE TABLE IF NOT EXISTS menu_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            price REAL NOT NULL,
            category TEXT NOT NULL,
            image TEXT,
            is_available INTEGER DEFAULT 1
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_number TEXT UNIQUE NOT NULL,
            customer_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            address TEXT NOT NULL,
            payment_method TEXT NOT NULL,
            status TEXT DEFAULT 'Received',
            total REAL NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            item_name TEXT NOT NULL,
            price REAL NOT NULL,
            quantity INTEGER NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders (id)
        )
    """)

    db.commit()

    # Seed menu items only if table is empty
    count = db.execute("SELECT COUNT(*) FROM menu_items").fetchone()[0]
    if count == 0:
        sample_items = [
            ("Margherita Pizza", "Classic pizza with mozzarella, basil & tomato sauce", 8.99, "Pizza", "pizza_margherita.jpg"),
            ("Pepperoni Pizza", "Loaded with pepperoni and mozzarella cheese", 10.49, "Pizza", "pizza_pepperoni.jpg"),
            ("Farmhouse Pizza", "Onion, capsicum, mushroom, tomato & corn", 9.99, "Pizza", "pizza_farmhouse.jpg"),
            ("Classic Cheeseburger", "Beef patty, cheddar, lettuce, tomato & special sauce", 6.99, "Burgers", "burger_classic.jpg"),
            ("Veggie Burger", "Grilled veggie patty with fresh greens", 5.99, "Burgers", "burger_veggie.jpg"),
            ("Chicken Burger", "Crispy fried chicken with mayo & pickles", 7.49, "Burgers", "burger_chicken.jpg"),
            ("Chicken Alfredo Pasta", "Creamy alfredo sauce with grilled chicken", 9.49, "Pasta", "pasta_alfredo.jpg"),
            ("Spaghetti Bolognese", "Slow-cooked meat sauce over spaghetti", 8.49, "Pasta", "pasta_bolognese.jpg"),
            ("Caesar Salad", "Romaine, parmesan, croutons & Caesar dressing", 5.49, "Salads", "salad_caesar.jpg"),
            ("Greek Salad", "Feta, olives, cucumber, tomato & olive oil", 5.99, "Salads", "salad_greek.jpg"),
            ("French Fries", "Crispy golden fries with a pinch of salt", 3.49, "Sides", "fries.jpg"),
            ("Garlic Bread", "Toasted bread with garlic butter & herbs", 3.99, "Sides", "garlic_bread.jpg"),
            ("Chocolate Brownie", "Warm fudgy brownie with chocolate drizzle", 4.49, "Desserts", "brownie.jpg"),
            ("New York Cheesecake", "Rich and creamy classic cheesecake slice", 4.99, "Desserts", "cheesecake.jpg"),
            ("Fresh Lemonade", "Chilled lemonade with fresh mint", 2.49, "Drinks", "lemonade.jpg"),
            ("Iced Coffee", "Cold brewed coffee served over ice", 3.29, "Drinks", "iced_coffee.jpg"),
        ]
        db.executemany(
            """INSERT INTO menu_items (name, description, price, category, image)
               VALUES (?, ?, ?, ?, ?)""",
            sample_items,
        )
        db.commit()

    db.close()


# ---------------------------------------------------------------------------
# Cart helpers (cart lives in the Flask session as {item_id: quantity})
# ---------------------------------------------------------------------------

def get_cart():
    return session.setdefault("cart", {})


def cart_details():
    """Return (list_of_cart_rows, subtotal) built from the current session cart."""
    cart = get_cart()
    if not cart:
        return [], 0.0

    db = get_db()
    ids = list(cart.keys())
    placeholders = ",".join("?" for _ in ids)
    rows = db.execute(
        f"SELECT * FROM menu_items WHERE id IN ({placeholders})", ids
    ).fetchall()

    items = []
    subtotal = 0.0
    for row in rows:
        qty = cart[str(row["id"])]
        line_total = row["price"] * qty
        subtotal += line_total
        items.append({
            "id": row["id"],
            "name": row["name"],
            "price": row["price"],
            "image": row["image"],
            "quantity": qty,
            "line_total": line_total,
        })
    return items, subtotal


# ---------------------------------------------------------------------------
# Routes - Customer facing
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    db = get_db()
    category = request.args.get("category", "All")
    search = request.args.get("q", "").strip()

    query = "SELECT * FROM menu_items WHERE is_available = 1"
    params = []

    if category != "All":
        query += " AND category = ?"
        params.append(category)

    if search:
        query += " AND name LIKE ?"
        params.append(f"%{search}%")

    query += " ORDER BY category, name"
    items = db.execute(query, params).fetchall()

    categories = db.execute(
        "SELECT DISTINCT category FROM menu_items ORDER BY category"
    ).fetchall()
    categories = ["All"] + [c["category"] for c in categories]

    cart_count = sum(get_cart().values())

    return render_template(
        "index.html",
        items=items,
        categories=categories,
        active_category=category,
        search=search,
        cart_count=cart_count,
    )


@app.route("/add-to-cart/<int:item_id>", methods=["POST"])
def add_to_cart(item_id):
    db = get_db()
    item = db.execute("SELECT id FROM menu_items WHERE id = ?", (item_id,)).fetchone()
    if item is None:
        return jsonify({"success": False, "error": "Item not found"}), 404

    cart = get_cart()
    key = str(item_id)
    cart[key] = cart.get(key, 0) + 1
    session["cart"] = cart

    cart_count = sum(cart.values())

    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return jsonify({"success": True, "cart_count": cart_count})

    flash("Item added to cart.")
    return redirect(url_for("index"))


@app.route("/cart")
def view_cart():
    items, subtotal = cart_details()
    delivery_fee = 2.50 if items else 0.0
    total = subtotal + delivery_fee
    return render_template(
        "cart.html",
        items=items,
        subtotal=subtotal,
        delivery_fee=delivery_fee,
        total=total,
    )


@app.route("/update-cart/<int:item_id>", methods=["POST"])
def update_cart(item_id):
    action = request.form.get("action")
    cart = get_cart()
    key = str(item_id)

    if key in cart:
        if action == "increase":
            cart[key] += 1
        elif action == "decrease":
            cart[key] -= 1
            if cart[key] <= 0:
                del cart[key]
        elif action == "remove":
            del cart[key]

    session["cart"] = cart
    return redirect(url_for("view_cart"))


@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    items, subtotal = cart_details()
    if not items:
        flash("Your cart is empty.")
        return redirect(url_for("index"))

    delivery_fee = 2.50
    total = subtotal + delivery_fee

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        payment_method = request.form.get("payment_method", "Cash on Delivery")

        errors = []
        if not name:
            errors.append("Name is required.")
        if not phone:
            errors.append("Phone number is required.")
        if not address:
            errors.append("Delivery address is required.")

        if errors:
            for e in errors:
                flash(e)
            return render_template(
                "checkout.html", items=items, subtotal=subtotal,
                delivery_fee=delivery_fee, total=total,
                form_data=request.form,
            )

        db = get_db()
        order_number = "FF-" + uuid.uuid4().hex[:8].upper()
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cur = db.execute(
            """INSERT INTO orders
               (order_number, customer_name, phone, address, payment_method, total, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (order_number, name, phone, address, payment_method, total, created_at),
        )
        order_id = cur.lastrowid

        for item in items:
            db.execute(
                """INSERT INTO order_items (order_id, item_name, price, quantity)
                   VALUES (?, ?, ?, ?)""",
                (order_id, item["name"], item["price"], item["quantity"]),
            )

        db.commit()

        session["cart"] = {}  # clear cart
        return redirect(url_for("order_success", order_number=order_number))

    return render_template(
        "checkout.html", items=items, subtotal=subtotal,
        delivery_fee=delivery_fee, total=total, form_data={},
    )


@app.route("/order-success/<order_number>")
def order_success(order_number):
    db = get_db()
    order = db.execute(
        "SELECT * FROM orders WHERE order_number = ?", (order_number,)
    ).fetchone()
    if order is None:
        return redirect(url_for("index"))

    order_items = db.execute(
        "SELECT * FROM order_items WHERE order_id = ?", (order["id"],)
    ).fetchall()

    return render_template("order_success.html", order=order, order_items=order_items)


# ---------------------------------------------------------------------------
# Routes - Simple admin views (no auth - for demo purposes only)
# ---------------------------------------------------------------------------

@app.route("/admin/orders")
def admin_orders():
    db = get_db()
    orders = db.execute(
        "SELECT * FROM orders ORDER BY created_at DESC"
    ).fetchall()
    return render_template("admin_orders.html", orders=orders)


@app.route("/admin/orders/<int:order_id>/status", methods=["POST"])
def update_order_status(order_id):
    new_status = request.form.get("status")
    db = get_db()
    db.execute("UPDATE orders SET status = ? WHERE id = ?", (new_status, order_id))
    db.commit()
    return redirect(url_for("admin_orders"))


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
