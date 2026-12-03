"""Notification centre and reminder actions."""
from flask import Blueprint, render_template, redirect, url_for, session, flash
from datetime import date
from utils.auth_utils import login_required
from utils.database import get_db
from utils.reminder_utils import generate_due_reminders, generate_trial_reminders

bp=Blueprint("notifications",__name__,url_prefix="/notifications")


@bp.route("")
@login_required
def index():
    uid=session["user_id"]; generate_due_reminders(uid); generate_trial_reminders(uid)
    db=get_db()
    postponed=db.execute("SELECT * FROM payment_decisions WHERE user_id=? AND decision='Postponed' AND remind_at<=?",(uid,date.today().isoformat())).fetchall()
    for decision in postponed:
        exists=db.execute("SELECT 1 FROM notifications WHERE user_id=? AND type='Postponed reminder' AND due_date=? AND message LIKE ?",(uid,decision["remind_at"],f"%{decision['subscription_name']}%" )).fetchone()
        if exists:
            continue
        db.execute("INSERT INTO notifications(user_id,subscription_id,type,title,message,due_date) VALUES(?,?,?,?,?,?)",(uid,decision["subscription_id"],"Postponed reminder",f"Postponed reminder: {decision['subscription_name']}",f"Your postponed review for {decision['subscription_name']} is due today.",decision["remind_at"]))
    db.commit()
    rows=db.execute("SELECT * FROM notifications WHERE user_id=? ORDER BY created_at DESC",(uid,)).fetchall()
    return render_template("notifications.html",notifications=rows)


@bp.post("/<int:notification_id>/read")
@login_required
def read(notification_id):
    db=get_db(); db.execute("UPDATE notifications SET is_read=1 WHERE id=? AND user_id=?",(notification_id,session["user_id"])); db.commit()
    return redirect(url_for("notifications.index"))


@bp.post("/read-all")
@login_required
def read_all():
    db=get_db(); db.execute("UPDATE notifications SET is_read=1 WHERE user_id=?",(session["user_id"])); db.commit(); flash("All notifications marked as read.","success")
    return redirect(url_for("notifications.index"))


@bp.post("/<int:notification_id>/delete")
@login_required
def delete(notification_id):
    db=get_db(); db.execute("DELETE FROM notifications WHERE id=? AND user_id=?",(notification_id,session["user_id"])); db.commit()
    return redirect(url_for("notifications.index"))
