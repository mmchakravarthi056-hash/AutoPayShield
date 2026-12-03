"""Subscription CRUD routes."""
from datetime import date
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from utils.auth_utils import login_required
from utils.database import get_db

bp = Blueprint("subscriptions", __name__, url_prefix="/subscriptions")
CATEGORIES = ["Entertainment", "Productivity", "Technology", "Education", "Health", "Shopping", "Other"]
CYCLES = ["Monthly", "Quarterly", "Half-Yearly", "Yearly"]
METHODS = ["UPI", "Debit Card", "Credit Card", "Other"]


def form_values():
    return {key: request.form.get(key, "").strip() for key in
            ["name", "category", "amount", "payment_method", "billing_cycle", "start_date", "next_renewal_date", "reminder_days", "status", "description", "cancellation_url", "trial_end_date"]} | {"is_free_trial": "1" if request.form.get("is_free_trial") == "on" else "0"}


def validate(v):
    errors = []
    if not (2 <= len(v["name"]) <= 100): errors.append("Name must contain 2 to 100 characters.")
    if v["category"] not in CATEGORIES: errors.append("Choose a valid category.")
    if v["payment_method"] not in METHODS: errors.append("Choose a valid payment method.")
    if v["billing_cycle"] not in CYCLES: errors.append("Choose a valid billing cycle.")
    if v["status"] not in ("Active", "Cancelled"): errors.append("Choose a valid status.")
    try:
        if float(v["amount"]) < 0: errors.append("Amount cannot be negative.")
    except ValueError: errors.append("Enter a valid amount.")
    for key in ("start_date", "next_renewal_date"):
        try: date.fromisoformat(v[key])
        except ValueError: errors.append("Enter valid start and renewal dates."); break
    try:
        if not 0 <= int(v["reminder_days"]) <= 90: errors.append("Reminder days must be between 0 and 90.")
    except ValueError: errors.append("Enter valid reminder days.")
    if v["is_free_trial"] == "1":
        try:
            date.fromisoformat(v["trial_end_date"])
        except ValueError:
            errors.append("Enter a valid free-trial end date.")
    return errors


@bp.route("")
@login_required
def index():
    db = get_db()
    search = request.args.get("q", "").strip()
    status = request.args.get("status", "")
    sql = "SELECT * FROM subscriptions WHERE user_id=?"
    params = [session["user_id"]]
    if search:
        sql += " AND (name LIKE ? OR category LIKE ?)"; params += [f"%{search}%", f"%{search}%"]
    if status in ("Active", "Cancelled"):
        sql += " AND status=?"; params.append(status)
    rows = db.execute(sql + " ORDER BY next_renewal_date", params).fetchall()
    return render_template("subscriptions.html", subscriptions=rows, search=search, status=status)


@bp.route("/add", methods=["GET", "POST"])
@login_required
def add():
    if request.method == "POST":
        v = form_values(); errors = validate(v)
        if errors:
            for e in errors: flash(e, "danger")
        else:
            get_db().execute("""INSERT INTO subscriptions(user_id,name,category,amount,payment_method,billing_cycle,start_date,next_renewal_date,reminder_days,status,description,cancellation_url,is_free_trial,trial_end_date)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", (session["user_id"],v["name"],v["category"],float(v["amount"]),v["payment_method"],v["billing_cycle"],v["start_date"],v["next_renewal_date"],int(v["reminder_days"]),v["status"],v["description"],v["cancellation_url"],int(v["is_free_trial"]),v["trial_end_date"] or None))
            get_db().commit(); flash("Subscription added.", "success"); return redirect(url_for("subscriptions.index"))
    return render_template("add_subscription.html", categories=CATEGORIES, cycles=CYCLES, methods=METHODS, item=None)


@bp.route("/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
def edit(item_id):
    db = get_db(); item = db.execute("SELECT * FROM subscriptions WHERE id=? AND user_id=?", (item_id,session["user_id"])).fetchone()
    if item is None: flash("Subscription not found.", "warning"); return redirect(url_for("subscriptions.index"))
    if request.method == "POST":
        v = form_values(); errors = validate(v)
        if errors:
            for e in errors: flash(e, "danger")
        else:
            db.execute("""UPDATE subscriptions SET name=?,category=?,amount=?,payment_method=?,billing_cycle=?,start_date=?,next_renewal_date=?,reminder_days=?,status=?,description=?,cancellation_url=?,is_free_trial=?,trial_end_date=? WHERE id=? AND user_id=?""",
              (v["name"],v["category"],float(v["amount"]),v["payment_method"],v["billing_cycle"],v["start_date"],v["next_renewal_date"],int(v["reminder_days"]),v["status"],v["description"],v["cancellation_url"],int(v["is_free_trial"]),v["trial_end_date"] or None,item_id,session["user_id"]))
            db.commit(); flash("Subscription updated.", "success"); return redirect(url_for("subscriptions.index"))
    return render_template("edit_subscription.html", categories=CATEGORIES, cycles=CYCLES, methods=METHODS, item=item)


@bp.post("/<int:item_id>/delete")
@login_required
def delete(item_id):
    db = get_db(); db.execute("DELETE FROM subscriptions WHERE id=? AND user_id=?", (item_id,session["user_id"])); db.commit()
    flash("Subscription deleted.", "success"); return redirect(url_for("subscriptions.index"))
