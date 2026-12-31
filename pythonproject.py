from __future__ import annotations

import os
import sqlite3
from datetime import datetime
from functools import wraps
from pathlib import Path
from typing import Any

from flask import Flask, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash


BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "store.db"
app = Flask(__name__)
app.secret_key = os.environ.get("STORE_SECRET_KEY", "change-this-development-secret")


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(error: BaseException | None = None) -> None:
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db() -> None:
    db = get_db()
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            is_admin INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT NOT NULL,
            price REAL NOT NULL,
            stock INTEGER NOT NULL DEFAULT 0,
            image TEXT NOT NULL DEFAULT 'placeholder.svg'
        );
        CREATE TABLE IF NOT EXISTS cart_items (
            id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            UNIQUE(user_id, product_id),
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(product_id) REFERENCES products(id)
        );
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL,
            total REAL NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            payment_status TEXT NOT NULL,
            FOREIGN KEY(user_id) REFERENCES users(id)
        );
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            unit_price REAL NOT NULL,
            FOREIGN KEY(order_id) REFERENCES orders(id),
            FOREIGN KEY(product_id) REFERENCES products(id)
        );
        """
    )
    columns = {row[1] for row in db.execute("PRAGMA table_info(products)").fetchall()}
    if "image" not in columns:
        db.execute("ALTER TABLE products ADD COLUMN image TEXT NOT NULL DEFAULT 'placeholder.svg'")

    products = [
        ("Laptop", "Reliable everyday laptop", 899.99, 12, "laptop.svg"),
        ("Headphones", "Wireless noise-canceling headphones", 149.99, 30, "headphones.svg"),
        ("Keyboard", "Mechanical keyboard", 79.99, 25, "keyboard.svg"),
        ("Mouse", "Ergonomic wireless mouse", 39.99, 40, "mouse.svg"),
        ("Monitor", "27-inch Full HD display", 249.99, 18, "monitor.svg"),
        ("Webcam", "1080p webcam with built-in microphone", 69.99, 22, "webcam.svg"),
        ("USB-C Hub", "7-in-1 multiport adapter", 49.99, 35, "usb-hub.svg"),
        ("Portable SSD", "1 TB high-speed external SSD", 119.99, 16, "ssd.svg"),
        ("Laptop Stand", "Adjustable aluminum laptop stand", 34.99, 28, "laptop-stand.svg"),
        ("Desk Lamp", "LED desk lamp with adjustable brightness", 29.99, 32, "desk-lamp.svg"),
        ("Smartphone", "Unlocked 128 GB smartphone", 499.99, 10, "smartphone.svg"),
        ("Smartwatch", "Fitness and notifications smartwatch", 199.99, 14, "smartwatch.svg"),
    ]
    for product in products:
        db.execute(
            """
            INSERT INTO products (name, description, price, stock, image)
            SELECT ?, ?, ?, ?, ?
            WHERE NOT EXISTS (SELECT 1 FROM products WHERE name = ?)
            """,
            (*product, product[0]),
        )
    for product in products:
        db.execute("UPDATE products SET image = ? WHERE name = ?", (product[4], product[0]))
    admin = db.execute("SELECT id FROM users WHERE email = ?", ("admin@example.com",)).fetchone()
    if admin is None:
        db.execute(
            "INSERT INTO users (name, email, password_hash, is_admin) VALUES (?, ?, ?, 1)",
            ("Administrator", "admin@example.com", generate_password_hash("admin123")),
        )
    db.commit()


def login_required(view: Any) -> Any:
    @wraps(view)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        if "user_id" not in session:
            flash("Please log in first.", "error")
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


def admin_required(view: Any) -> Any:
    @wraps(view)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        if not session.get("is_admin"):
            flash("Administrator access required.", "error")
            return redirect(url_for("index"))
        return view(*args, **kwargs)

    return wrapped


@app.before_request
def before_request() -> None:
    init_db()


@app.context_processor
def inject_user() -> dict[str, Any]:
    user = None
    if session.get("user_id"):
        user = get_db().execute("SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()
    return {"current_user": user}


@app.route("/")
def index() -> str:
    query = request.args.get("q", "").strip()
    if query:
        products = get_db().execute(
            "SELECT * FROM products WHERE name LIKE ? OR description LIKE ? ORDER BY name",
            (f"%{query}%", f"%{query}%"),
        ).fetchall()
    else:
        products = get_db().execute("SELECT * FROM products ORDER BY name").fetchall()
    return render_template("catalog.html", products=products, query=query)


@app.route("/register", methods=["GET", "POST"])
def register() -> str:
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or len(password) < 6:
            flash("Enter a name, valid email, and a password of at least 6 characters.", "error")
        else:
            try:
                get_db().execute(
                    "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                    (name, email, generate_password_hash(password)),
                )
                get_db().commit()
                flash("Account created. Please log in.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("That email is already registered.", "error")
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login() -> str:
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["is_admin"] = bool(user["is_admin"])
            return redirect(url_for("index"))
        flash("Invalid email or password.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout() -> Any:
    session.clear()
    return redirect(url_for("index"))


@app.route("/cart")
@login_required
def cart() -> str:
    db = get_db()
    items = db.execute(
        """
        SELECT p.id, p.name, p.price, p.stock, c.quantity
        FROM cart_items c JOIN products p ON p.id = c.product_id
        WHERE c.user_id = ? ORDER BY p.name
        """,
        (session["user_id"],),
    ).fetchall()
    total = sum(item["price"] * item["quantity"] for item in items)
    return render_template("cart.html", items=items, total=total)


@app.route("/cart/add/<int:product_id>", methods=["POST"])
@login_required
def add_to_cart(product_id: int) -> Any:
    db = get_db()
    product = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if product is None or product["stock"] < 1:
        flash("That product is unavailable.", "error")
        return redirect(url_for("index"))
    existing = db.execute(
        "SELECT quantity FROM cart_items WHERE user_id = ? AND product_id = ?",
        (session["user_id"], product_id),
    ).fetchone()
    quantity = (existing["quantity"] if existing else 0) + 1
    if quantity > product["stock"]:
        flash("No more inventory is available.", "error")
    else:
        db.execute(
            """
            INSERT INTO cart_items (user_id, product_id, quantity) VALUES (?, ?, 1)
            ON CONFLICT(user_id, product_id) DO UPDATE SET quantity = quantity + 1
            """,
            (session["user_id"], product_id),
        )
        db.commit()
    return redirect(url_for("index"))


@app.route("/cart/remove/<int:product_id>", methods=["POST"])
@login_required
def remove_from_cart(product_id: int) -> Any:
    db = get_db()
    db.execute(
        "DELETE FROM cart_items WHERE user_id = ? AND product_id = ?",
        (session["user_id"], product_id),
    )
    db.commit()
    return redirect(url_for("cart"))


@app.route("/checkout", methods=["POST"])
@login_required
def checkout() -> Any:
    db = get_db()
    items = db.execute(
        """
        SELECT p.id, p.name, p.price, p.stock, c.quantity
        FROM cart_items c JOIN products p ON p.id = c.product_id
        WHERE c.user_id = ?
        """,
        (session["user_id"],),
    ).fetchall()
    if not items:
        flash("Your cart is empty.", "error")
        return redirect(url_for("cart"))
    if any(item["quantity"] > item["stock"] for item in items):
        flash("A product in your cart is out of stock.", "error")
        return redirect(url_for("cart"))
    total = sum(item["price"] * item["quantity"] for item in items)
    cursor = db.execute(
        "INSERT INTO orders (user_id, total, status, created_at, payment_status) VALUES (?, ?, 'placed', ?, 'simulated paid')",
        (session["user_id"], total, datetime.now().isoformat(timespec="seconds")),
    )
    order_id = cursor.lastrowid
    for item in items:
        db.execute(
            "INSERT INTO order_items (order_id, product_id, quantity, unit_price) VALUES (?, ?, ?, ?)",
            (order_id, item["id"], item["quantity"], item["price"]),
        )
        db.execute("UPDATE products SET stock = stock - ? WHERE id = ?", (item["quantity"], item["id"]))
    db.execute("DELETE FROM cart_items WHERE user_id = ?", (session["user_id"],))
    db.commit()
    flash("Payment simulated successfully. Order placed.", "success")
    return redirect(url_for("orders"))


@app.route("/orders")
@login_required
def orders() -> str:
    orders = get_db().execute(
        "SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC", (session["user_id"],)
    ).fetchall()
    return render_template("orders.html", orders=orders)


@app.route("/orders/<int:order_id>/cancel", methods=["POST"])
@login_required
def cancel_order(order_id: int) -> Any:
    db = get_db()
    order = db.execute(
        "SELECT * FROM orders WHERE id = ? AND user_id = ?", (order_id, session["user_id"])
    ).fetchone()
    if order is None:
        flash("Order not found.", "error")
    elif order["status"] == "cancelled":
        flash("Order is already cancelled.", "error")
    else:
        items = db.execute("SELECT * FROM order_items WHERE order_id = ?", (order_id,)).fetchall()
        for item in items:
            db.execute("UPDATE products SET stock = stock + ? WHERE id = ?", (item["quantity"], item["product_id"]))
        db.execute("UPDATE orders SET status = 'cancelled' WHERE id = ?", (order_id,))
        db.commit()
        flash("Order cancelled and inventory restored.", "success")
    return redirect(url_for("orders"))


@app.route("/admin")
@admin_required
def admin() -> str:
    db = get_db()
    products = db.execute("SELECT * FROM products ORDER BY name").fetchall()
    counts = db.execute(
        "SELECT COUNT(*) AS orders, COALESCE(SUM(total), 0) AS revenue FROM orders"
    ).fetchone()
    return render_template("admin.html", products=products, counts=counts)


@app.route("/admin/products", methods=["POST"])
@admin_required
def update_product() -> Any:
    product_id = int(request.form["product_id"])
    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()
    price = float(request.form.get("price", "0"))
    stock = int(request.form.get("stock", "0"))
    if not name or price < 0 or stock < 0:
        flash("Invalid product values.", "error")
    else:
        get_db().execute(
            "UPDATE products SET name = ?, description = ?, price = ?, stock = ? WHERE id = ?",
            (name, description, price, stock, product_id),
        )
        get_db().commit()
        flash("Product updated.", "success")
    return redirect(url_for("admin"))


if __name__ == "__main__":
    app.run(debug=True)