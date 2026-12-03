"""Create one in-app reminder per subscription and reminder milestone."""
from datetime import date
from .database import get_db


def generate_due_reminders(user_id=None):
    db = get_db()
    query = "SELECT * FROM subscriptions WHERE status='Active'"
    params = []
    if user_id is not None:
        query += " AND user_id=?"
        params.append(user_id)
    rows = db.execute(query, params).fetchall()
    today = date.today()
    created = 0
    for sub in rows:
        try:
            due = date.fromisoformat(sub["next_renewal_date"])
        except (TypeError, ValueError):
            continue
        days_left = (due - today).days
        if days_left not in (7, 3, 1, 0, sub["reminder_days"]):
            continue
        date_key = today.isoformat()
        already = db.execute("SELECT 1 FROM reminder_logs WHERE subscription_id=? AND reminder_date=? AND days_before=?",
                             (sub["id"], date_key, days_left)).fetchone()
        if already:
            continue
        label = "today" if days_left == 0 else f"in {days_left} day{'s' if days_left != 1 else ''}"
        kind = "Renewal due today" if days_left == 0 else "Upcoming renewal"
        db.execute("INSERT INTO notifications(user_id,subscription_id,type,title,message,due_date) VALUES(?,?,?,?,?,?)",
                   (sub["user_id"], sub["id"], kind, f"{sub['name']} renews {label}",
                    f"₹{sub['amount']:,.2f} is scheduled for {sub['next_renewal_date']}. Review your decision before renewal.",
                    sub["next_renewal_date"]))
        db.execute("INSERT INTO reminder_logs(user_id,subscription_id,reminder_date,days_before) VALUES(?,?,?,?)",
                   (sub["user_id"], sub["id"], date_key, days_left))
        created += 1
    db.commit()
    return created


def generate_trial_reminders(user_id):
    """Create in-app alerts for free trials ending in 7, 3, 1 or 0 days."""
    db = get_db()
    today = date.today()
    rows = db.execute(
        "SELECT * FROM subscriptions WHERE user_id=? AND status='Active' AND is_free_trial=1 AND trial_end_date IS NOT NULL",
        (user_id,)
    ).fetchall()
    for sub in rows:
        try:
            days_left = (date.fromisoformat(sub["trial_end_date"]) - today).days
        except (TypeError, ValueError):
            continue
        if days_left not in (7, 3, 1, 0):
            continue
        already = db.execute(
            "SELECT 1 FROM trial_reminder_logs WHERE subscription_id=? AND reminder_date=? AND days_before=?",
            (sub["id"], today.isoformat(), days_left)
        ).fetchone()
        if already:
            continue
        label = "ends today" if days_left == 0 else f"ends in {days_left} day{'s' if days_left != 1 else ''}"
        db.execute(
            "INSERT INTO notifications(user_id,subscription_id,type,title,message,due_date) VALUES(?,?,?,?,?,?)",
            (user_id, sub["id"], "Free trial ending", f"{sub['name']} trial {label}",
             f"Your free trial {label} ({sub['trial_end_date']}). Expected renewal amount: ₹{sub['amount']:,.2f}. Review the provider's terms before the trial ends.",
             sub["trial_end_date"])
        )
        db.execute(
            "INSERT INTO trial_reminder_logs(user_id,subscription_id,reminder_date,days_before) VALUES(?,?,?,?)",
            (user_id, sub["id"], today.isoformat(), days_left)
        )
    db.commit()
