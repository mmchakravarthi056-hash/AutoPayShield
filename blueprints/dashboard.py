
"""Main dashboard, smart insights and upcoming renewals."""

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

    subs = db.execute(
        "SELECT * FROM subscriptions WHERE user_id=? ORDER BY next_renewal_date",
        (uid,)
    ).fetchall()

    active = [s for s in subs if s["status"] == "Active"]

    today = date.today()

    upcoming = [
        s for s in active
        if 0 <= (date.fromisoformat(s["next_renewal_date"]) - today).days <= 30
    ]

    decisions = db.execute(
        "SELECT decision, COUNT(*) AS total FROM payment_decisions WHERE user_id=? GROUP BY decision",
        (uid,)
    ).fetchall()

    counts = {row["decision"]: row["total"] for row in decisions}

    recent = db.execute(
        "SELECT * FROM payment_decisions WHERE user_id=? ORDER BY created_at DESC LIMIT 5",
        (uid,)
    ).fetchall()

    factor = {
        "Monthly": 1,
        "Quarterly": 1/3,
        "Half-Yearly": 1/6,
        "Yearly": 1/12
    }

    monthly = sum(
        float(s["amount"]) * factor.get(s["billing_cycle"], 1)
        for s in active
    )

    categories = {}

    for sub in active:
        category = sub["category"]
        cost = float(sub["amount"]) * factor.get(sub["billing_cycle"], 1)

        categories[category] = categories.get(category, 0) + cost

    notifications = db.execute(
        "SELECT * FROM notifications WHERE user_id=? ORDER BY created_at DESC LIMIT 5",
        (uid,)
    ).fetchall()

    calls = [
        s for s in upcoming
        if (date.fromisoformat(s["next_renewal_date"]) - today).days <= 3
    ]

    return render_template(
        "dashboard.html",
        subs=subs,
        active=active,
        upcoming=upcoming,
        monthly=monthly,
        approved=counts.get("Approved", 0),
        rejected=counts.get("Rejected", 0),
        recent=recent,
        notifications=notifications,
        categories=categories,
        calls=calls
    )


@bp.route("/insights", methods=["GET", "POST"])
@login_required
def insights():

    uid = session["user_id"]
    db = get_db()

    active = db.execute(
        "SELECT * FROM subscriptions WHERE user_id=? AND status='Active'",
        (uid,)
    ).fetchall()

    today = date.today()

    factor = {
        "Monthly": 1,
        "Quarterly": 1/3,
        "Half-Yearly": 1/6,
        "Yearly": 1/12
    }

    # Monthly and yearly spending
    monthly = sum(
        float(s["amount"]) * factor.get(s["billing_cycle"], 1)
        for s in active
    )

    yearly = monthly * 12

    # Upcoming renewals within seven days
    due_soon = []

    for s in active:
        days = (
            date.fromisoformat(s["next_renewal_date"]) - today
        ).days

        if 0 <= days <= 7:
            due_soon.append(s)

    # Free trial information
    trials = db.execute(
        """SELECT * FROM subscriptions
           WHERE user_id=? AND status='Active'
           AND is_free_trial=1 AND trial_end_date IS NOT NULL
           ORDER BY trial_end_date""",
        (uid,)
    ).fetchall()

    trial_warnings = []

    for trial in trials:
        days = (
            date.fromisoformat(trial["trial_end_date"]) - today
        ).days

        if 0 <= days <= 7:
            trial_warnings.append(trial)

    # Duplicate subscription detection
    grouped = {}

    for s in active:
        name = s["name"].strip().lower()
        grouped.setdefault(name, []).append(s)

    duplicates = []

    for name, items in grouped.items():

        if len(items) > 1:

            cost = sum(
                float(s["amount"]) * factor.get(s["billing_cycle"], 1)
                for s in items
            )

            duplicates.append({
                "name": items[0]["name"],
                "count": len(items),
                "monthly_cost": cost
            })

    # Category spending
    category_totals = {}

    for s in active:

        category = s["category"]

        cost = (
            float(s["amount"]) *
            factor.get(s["billing_cycle"], 1)
        )

        category_totals[category] = (
            category_totals.get(category, 0) + cost
        )

    top_category = (
        max(category_totals, key=category_totals.get)
        if category_totals else "Not available"
    )

    # Subscription health score
    reminders_set = sum(
        1 for s in active if s["reminder_days"] >= 1
    )

    reminder_points = (
        40 if not active
        else round(40 * reminders_set / len(active))
    )

    upcoming_points = (
        30 if not active
        else (30 if due_soon else 20)
    )

    hygiene_points = (
        30 if len(active) <= 5
        else max(10, 30 - (len(active) - 5) * 2)
    )

    health_score = min(
        100,
        reminder_points + upcoming_points + hygiene_points
    )

    # Smart savings recommendations
    savings_tips = []

    if duplicates:

        for item in duplicates:

            savings_tips.append(
                f"Review duplicate {item['name']} subscriptions. "
                f"Their combined estimated monthly cost is "
                f"₹{item['monthly_cost']:.2f}."
            )

    if monthly > 2000:

        savings_tips.append(
            "Your monthly subscription spending is above ₹2,000. "
            "Review services you no longer use."
        )

    if trial_warnings:

        savings_tips.append(
            f"{len(trial_warnings)} free trial(s) expire within "
            "the next seven days. Check their conversion terms."
        )

    if not savings_tips:

        savings_tips.append(
            "Your subscriptions look organized. Continue checking "
            "renewal dates and reviewing unused services."
        )

    # Renewal risk alerts
    risk_alerts = []

    for s in due_soon:

        risk_alerts.append(
            f"{s['name']} renews on {s['next_renewal_date']} "
            f"for ₹{float(s['amount']):.2f}."
        )

    for trial in trial_warnings:

        risk_alerts.append(
            f"{trial['name']} free trial ends on "
            f"{trial['trial_end_date']}."
        )

    # Smart Subscription Advisor
    question = (
        request.form.get("question", "").strip()
        if request.method == "POST" else ""
    )

    answer = None

    if question:

        q = question.lower()

        if any(w in q for w in ["duplicate", "same subscription"]):

            answer = (
                f"You have {len(duplicates)} possible duplicate "
                "subscription group(s). Review them before cancelling."
            )

        elif any(w in q for w in ["monthly", "spend", "cost", "budget"]):

            answer = (
                f"Your estimated monthly subscription spending "
                f"is ₹{monthly:,.2f}."
            )

        elif any(w in q for w in ["yearly", "annual", "year"]):

            answer = (
                f"Your estimated yearly subscription spending "
                f"is ₹{yearly:,.2f}."
            )

        elif any(w in q for w in ["trial", "free"]):

            answer = (
                f"You have {len(trials)} active free trial(s). "
                f"{len(trial_warnings)} expire within seven days."
            )

        elif any(w in q for w in ["renew", "upcoming", "week"]):

            answer = (
                f"You have {len(due_soon)} subscription renewal(s) "
                "within the next seven days."
            )

        elif any(w in q for w in ["save", "saving", "reduce", "cancel"]):

            answer = " ".join(savings_tips)

        elif any(w in q for w in ["category", "highest"]):

            answer = (
                f"Your highest monthly-spending category is "
                f"{top_category}."
            )

        else:

            answer = (
                f"Monthly spending: ₹{monthly:,.2f}. "
                f"Yearly estimate: ₹{yearly:,.2f}. "
                f"Possible duplicate groups: {len(duplicates)}. "
                f"Upcoming renewals: {len(due_soon)}. "
                f"Active free trials: {len(trials)}. "
                "Ask about spending, duplicates, trials or renewals."
            )

    # Personalized recommendations
    tips = []

    if active and reminders_set < len(active):
        tips.append(
            "Set reminders for all your active subscriptions."
        )

    if due_soon:
        tips.append(
            f"Review {len(due_soon)} upcoming renewal(s)."
        )

    if duplicates:
        tips.append(
            f"Review {len(duplicates)} possible duplicate group(s)."
        )

    if trial_warnings:
        tips.append(
            f"Check {len(trial_warnings)} free trial(s) expiring soon."
        )

    if not tips:
        tips.append(
            "Your subscriptions look organized. Keep your records updated."
        )

    return render_template(
        "insights.html",
        health_score=health_score,
        monthly=monthly,
        yearly=yearly,
        active_count=len(active),
        due_soon=due_soon,
        top_category=top_category,
        trials=trials,
        question=question,
        answer=answer,
        tips=tips,
        duplicates=duplicates,
        savings_tips=savings_tips,
        risk_alerts=risk_alerts,
        trial_warnings=trial_warnings
    )


@bp.route("/reminders")
@login_required
def reminders():

    db = get_db()

    rows = db.execute(
        """SELECT * FROM subscriptions
           WHERE user_id=? AND status='Active'
           ORDER BY next_renewal_date""",
        (session["user_id"],)
    ).fetchall()

    return render_template(
        "reminders.html",
        subscriptions=rows
    )
