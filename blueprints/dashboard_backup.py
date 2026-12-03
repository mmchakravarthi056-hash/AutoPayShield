"""Main dashboard and upcoming renewal list."""
from datetime import date
from flask import Blueprint, render_template, session, request
from utils.auth_utils import login_required
from utils.database import get_db
from utils.reminder_utils import generate_due_reminders, generate_trial_reminders

bp = Blueprint("dashboard", __name__)


@bp.route("/dashboard")
@login_required
def index():
    uid = session["user_id"]
    generate_due_reminders(uid)
    generate_trial_reminders(uid)
    db = get_db()
    subs = db.execute("SELECT * FROM subscriptions WHERE user_id=? ORDER BY next_renewal_date", (uid,)).fetchall()
    active = [s for s in subs if s["status"] == "Active"]
    upcoming = [s for s in active if 0 <= (date.fromisoformat(s["next_renewal_date"]) - date.today()).days <= 30]
    decisions = db.execute("SELECT decision, COUNT(*) AS total FROM payment_decisions WHERE user_id=? GROUP BY decision", (uid,)).fetchall()
    counts = {row["decision"]: row["total"] for row in decisions}
    recent = db.execute("SELECT * FROM payment_decisions WHERE user_id=? ORDER BY created_at DESC LIMIT 5", (uid,)).fetchall()
    monthly = sum(s["amount"] * ({"Monthly": 1, "Quarterly": 1/3, "Half-Yearly": 1/6, "Yearly": 1/12}.get(s["billing_cycle"], 1)) for s in active)
    categories = {}
    factor = {"Monthly": 1, "Quarterly": 1/3, "Half-Yearly": 1/6, "Yearly": 1/12}
    for sub in active:
        categories[sub["category"]] = categories.get(sub["category"], 0) + sub["amount"] * factor.get(sub["billing_cycle"], 1)
    notifications = db.execute("SELECT * FROM notifications WHERE user_id=? ORDER BY created_at DESC LIMIT 5", (uid,)).fetchall()
    calls = [s for s in upcoming if (date.fromisoformat(s["next_renewal_date"]) - date.today()).days <= 3]
    return render_template("dashboard.html", subs=subs, active=active, upcoming=upcoming,
                           monthly=monthly, approved=counts.get("Approved", 0), rejected=counts.get("Rejected", 0),
                           recent=recent, notifications=notifications, categories=categories, calls=calls)


@bp.route("/insights", methods=["GET", "POST"])
@login_required
def insights():
    uid = session["user_id"]
    db = get_db()
    active = db.execute("SELECT * FROM subscriptions WHERE user_id=? AND status='Active'", (uid,)).fetchall()
    factor = {"Monthly": 1, "Quarterly": 1/3, "Half-Yearly": 1/6, "Yearly": 1/12}
    monthly = sum(float(s["amount"]) * factor.get(s["billing_cycle"], 1) for s in active)
    today = date.today()
    due_soon = [s for s in active if 0 <= (date.fromisoformat(s["next_renewal_date"]) - today).days <= 7]
    reminders_set = sum(1 for s in active if s["reminder_days"] >= 1)
    # Transparent heuristic: reminder coverage (40), upcoming review visibility (30), and active-plan hygiene (30).
    reminder_points = 40 if not active else round(40 * reminders_set / len(active))
    upcoming_points = 30 if not active else (30 if due_soon else 20)
    hygiene_points = 30 if len(active) <= 5 else max(10, 30 - (len(active) - 5) * 2)
    health_score = min(100, reminder_points + upcoming_points + hygiene_points)
    category_totals = {}
    for sub in active:
        category_totals[sub["category"]] = category_totals.get(sub["category"], 0) + float(sub["amount"]) * factor.get(sub["billing_cycle"], 1)
    top_category = max(category_totals, key=category_totals.get) if category_totals else "not available"
    trials = db.execute("SELECT * FROM subscriptions WHERE user_id=? AND status='Active' AND is_free_trial=1 AND trial_end_date IS NOT NULL ORDER BY trial_end_date", (uid,)).fetchall()
    question = request.form.get("question", "").strip() if request.method == "POST" else ""
    answer = None
    if question:
        q = question.lower()
        if any(word in q for word in ("monthly", "spend", "cost", "budget", "total")):
            answer = f"Your estimated monthly subscription spending is ₹{monthly:,.2f}, based on the billing cycles saved in your account."
        elif any(word in q for word in ("yearly", "annual", "year")):
            answer = f"Your estimated yearly subscription spending is ₹{monthly * 12:,.2f}."
        elif any(word in q for word in ("most", "category", "highest")):
            answer = f"Your highest monthly-spend category is {top_category}."
        elif any(word in q for word in ("trial", "free")):
            answer = f"You currently have {len(trials)} active free trial(s) recorded."
        elif any(word in q for word in ("renew", "upcoming", "week")):
            answer = f"You have {len(due_soon)} active subscription(s) renewing in the next 7 days."
        elif any(word in q for word in ("save", "saving", "cancel", "unused")):
            answer = "Review subscriptions you no longer use, starting with the highest monthly-equivalent cost. AutoPayShield can estimate savings, but you must cancel through the provider's official service."
        else:
            answer = f"I can summarize your monthly spending (₹{monthly:,.2f}), yearly estimate (₹{monthly * 12:,.2f}), highest category ({top_category}), upcoming renewals ({len(due_soon)}) and active trials ({len(trials)}). Try asking about one of these."
    tips = []
    if active and reminders_set < len(active):
        tips.append("Set a reminder lead time for every active subscription.")
    if due_soon:
        tips.append(f"Review {len(due_soon)} renewal(s) due within seven days.")
    if trials:
        tips.append(f"Check the terms for {len(trials)} active free trial(s) and their conversion dates.")
    if not tips:
        tips.append("Your tracked subscriptions look organized. Keep renewal dates and amounts up to date.")
    return render_template("insights.html", health_score=health_score, monthly=monthly,
        yearly=monthly * 12, active_count=len(active), due_soon=due_soon,
        top_category=top_category, trials=trials, question=question, answer=answer, tips=tips)


@bp.route("/reminders")
@login_required
def reminders():
    db = get_db()
    rows = db.execute("SELECT * FROM subscriptions WHERE user_id=? AND status='Active' ORDER BY next_renewal_date", (session["user_id"],)).fetchall()
    return render_template("reminders.html", subscriptions=rows)
