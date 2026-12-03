"""Registration, login, and logout routes."""
import re
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
from utils.database import get_db, seed_demo_data

bp = Blueprint("auth", __name__)


@bp.route("/", methods=["GET", "POST"])
@bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("dashboard.index"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = get_db().execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            return redirect(url_for("dashboard.index"))
        flash("Email or password is incorrect.", "danger")
    return render_template("login.html")


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if len(name) < 2 or len(name) > 80:
            flash("Name must contain 2 to 80 characters.", "danger")
        elif not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
            flash("Enter a valid email address.", "danger")
        elif len(password) < 8:
            flash("Use a password with at least 8 characters.", "danger")
        else:
            db = get_db()
            try:
                cursor = db.execute("INSERT INTO users(name,email,password_hash) VALUES(?,?,?)",
                                    (name, email, generate_password_hash(password)))
                db.commit()
                seed_demo_data(cursor.lastrowid)
                flash("Your account is ready. Sign in to continue.", "success")
                return redirect(url_for("auth.login"))
            except Exception:
                db.rollback()
                flash("That email is already registered.", "warning")
    return render_template("register.html")


@bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        flash("Password reset email is not configured. Contact your local administrator to reset this demo account.", "info")
    return render_template("forgot_password.html")


@bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("auth.login"))
