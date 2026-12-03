"""Record approve, postpone, and reject intentions."""
from datetime import date, timedelta
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from utils.auth_utils import login_required
from utils.database import get_db

bp = Blueprint("payments", __name__)


@bp.route("/payment-protection")
@login_required
def index():
    rows = get_db().execute("SELECT * FROM subscriptions WHERE user_id=? AND status='Active' ORDER BY next_renewal_date", (session["user_id"],)).fetchall()
    return render_template("payment_protection.html", subscriptions=rows)


@bp.post("/payment/<int:item_id>/<decision>")
@login_required
def decide(item_id, decision):
    decision = decision.title()
    if decision not in ("Approved", "Postponed", "Rejected"):
        flash("That decision is not supported.", "danger"); return redirect(url_for("payments.index"))
    db = get_db(); uid = session["user_id"]
    sub = db.execute("SELECT * FROM subscriptions WHERE id=? AND user_id=? AND status='Active'", (item_id,uid)).fetchone()
    if sub is None:
        flash("Active subscription not found.", "warning"); return redirect(url_for("payments.index"))
    remind_at = None
    if decision == "Postponed":
        try:
            remind_at = date.fromisoformat(request.form.get("remind_at", ""))
            if remind_at <= date.today(): raise ValueError()
        except ValueError:
            flash("Choose a reminder date in the future.", "danger"); return redirect(url_for("payments.index"))
        db.execute("INSERT INTO notifications(user_id,subscription_id,type,title,message,due_date) VALUES(?,?,?,?,?,?)",
                   (uid,item_id,"Postponed reminder",f"Reminder set for {sub['name']}",f"We will show an in-app reminder on {remind_at.isoformat()}.",remind_at.isoformat()))
    if decision == "Rejected":
        db.execute("UPDATE subscriptions SET status='Cancelled' WHERE id=? AND user_id=?", (item_id,uid))
        db.execute("INSERT INTO notifications(user_id,subscription_id,type,title,message,due_date) VALUES(?,?,?,?,?,?)",
                   (uid,item_id,"Subscription cancelled",f"Decision recorded for {sub['name']}","Your intention to stop this subscription was recorded. You may still need to cancel the mandate with the provider.",sub["next_renewal_date"]))
    message = {"Approved":"Your intention to continue was recorded.","Postponed":f"Reminder set for {remind_at.isoformat()}.","Rejected":"Your intention to stop was recorded. Follow the provider's official steps to cancel the subscription and payment mandate."}[decision]
    db.execute("INSERT INTO payment_decisions(user_id,subscription_id,subscription_name,amount,renewal_date,decision,remind_at) VALUES(?,?,?,?,?,?,?)",
               (uid,item_id,sub["name"],sub["amount"],sub["next_renewal_date"],decision,remind_at.isoformat() if remind_at else None))
    db.execute("INSERT INTO notifications(user_id,subscription_id,type,title,message,due_date) VALUES(?,?,?,?,?,?)",
               (uid,item_id,"Payment decision required",f"{decision} recorded: {sub['name']}",message,sub["next_renewal_date"]))
    db.commit(); flash(message, "success" if decision != "Rejected" else "warning")
    return redirect(url_for("payments.index"))
