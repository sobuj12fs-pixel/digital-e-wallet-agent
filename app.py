import os
import secrets
import sqlite3
from functools import wraps
from datetime import datetime, timezone
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
DB_PATH = os.environ.get("DATABASE_PATH", "wallet.db")
ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD_HASH = os.environ.get("ADMIN_PASSWORD_HASH")

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                phone TEXT NOT NULL,
                method TEXT NOT NULL,
                amount REAL NOT NULL,
                transaction_id TEXT NOT NULL UNIQUE,
                note TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'Pending',
                created_at TEXT NOT NULL,
                reviewed_at TEXT DEFAULT NULL
            )
        """)

def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]

app.jinja_env.globals["csrf_token"] = csrf_token

def check_csrf():
    token = request.form.get("csrf_token", "")
    if not token or not secrets.compare_digest(token, session.get("csrf", "")):
        abort(400, "Invalid form token. Refresh the page and try again.")

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

@app.after_request
def security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "same-origin"
    response.headers["Cache-Control"] = "no-store"
    return response

@app.route("/", methods=["GET", "POST"])
def home():
    if request.method == "POST":
        check_csrf()
        name = request.form.get("customer_name", "").strip()[:80]
        phone = request.form.get("phone", "").strip()[:30]
        method = request.form.get("method", "").strip()
        txid = request.form.get("transaction_id", "").strip()[:100]
        note = request.form.get("note", "").strip()[:250]
        try:
            amount = float(request.form.get("amount", ""))
        except ValueError:
            amount = 0
        if not name or not phone or method not in ("bKash", "Nagad", "Rocket") or not txid or amount <= 0 or amount > 10000000:
            flash("সব তথ্য সঠিকভাবে পূরণ করুন।", "error")
            return redirect(url_for("home"))
        try:
            with db() as conn:
                conn.execute(
                    """INSERT INTO submissions
                    (customer_name, phone, method, amount, transaction_id, note, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (name, phone, method, amount, txid, note,
                     datetime.now(timezone.utc).isoformat())
                )
            flash("আবেদন জমা হয়েছে। যাচাই শেষে স্ট্যাটাস আপডেট হবে।", "success")
        except sqlite3.IntegrityError:
            flash("এই Transaction ID আগে জমা হয়েছে।", "error")
        return redirect(url_for("home"))
    return render_template("home.html")

@app.route("/status", methods=["GET", "POST"])
def status():
    result = None
    if request.method == "POST":
        txid = request.form.get("transaction_id", "").strip()
        with db() as conn:
            result = conn.execute(
                "SELECT transaction_id, status, created_at FROM submissions WHERE transaction_id = ?",
                (txid,)
            ).fetchone()
    return render_template("status.html", result=result)

@app.route("/admin/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        check_csrf()
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        if (username == ADMIN_USERNAME and ADMIN_PASSWORD_HASH
                and check_password_hash(ADMIN_PASSWORD_HASH, password)):
            session.clear()
            session["admin"] = True
            session["csrf"] = secrets.token_urlsafe(32)
            return redirect(url_for("dashboard"))
        flash("লগইন তথ্য সঠিক নয়। ADMIN_PASSWORD_HASH সেট করা আছে কি না দেখুন।", "error")
    return render_template("login.html")

@app.route("/admin")
@admin_required
def dashboard():
    with db() as conn:
        rows = conn.execute("SELECT * FROM submissions ORDER BY id DESC LIMIT 500").fetchall()
        counts = {
            "Pending": conn.execute("SELECT COUNT(*) FROM submissions WHERE status='Pending'").fetchone()[0],
            "Approved": conn.execute("SELECT COUNT(*) FROM submissions WHERE status='Approved'").fetchone()[0],
            "Rejected": conn.execute("SELECT COUNT(*) FROM submissions WHERE status='Rejected'").fetchone()[0],
        }
    return render_template("dashboard.html", rows=rows, counts=counts)

@app.post("/admin/review/<int:item_id>")
@admin_required
def review(item_id):
    check_csrf()
    action = request.form.get("action")
    if action not in ("Approved", "Rejected"):
        abort(400)
    with db() as conn:
        conn.execute(
            "UPDATE submissions SET status=?, reviewed_at=? WHERE id=?",
            (action, datetime.now(timezone.utc).isoformat(), item_id)
        )
    flash(f"স্ট্যাটাস {action} করা হয়েছে।", "success")
    return redirect(url_for("dashboard"))

@app.route("/admin/logout", methods=["POST"])
@admin_required
def logout():
    check_csrf()
    session.clear()
    return redirect(url_for("home"))

@app.errorhandler(400)
def bad_request(error):
    return render_template("error.html", message=getattr(error, "description", "Bad request")), 400

init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
