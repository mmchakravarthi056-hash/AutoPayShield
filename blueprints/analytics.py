"""Database-backed spending analytics."""
from flask import Blueprint, render_template, session
from utils.auth_utils import login_required
from utils.database import get_db

bp = Blueprint("analytics", __name__)


@bp.route("/analytics")
@login_required
def index():
    db=get_db(); uid=session["user_id"]
    subs=db.execute("SELECT * FROM subscriptions WHERE user_id=?",(uid,)).fetchall()
    active=[s for s in subs if s["status"]=="Active"]
    factor={"Monthly":1,"Quarterly":1/3,"Half-Yearly":1/6,"Yearly":1/12}
    monthly=sum(s["amount"]*factor.get(s["billing_cycle"],1) for s in active)
    category={}; service={}
    for s in active:
        category[s["category"]]=category.get(s["category"],0)+s["amount"]*factor.get(s["billing_cycle"],1)
        service[s["name"]]=s["amount"]*factor.get(s["billing_cycle"],1)
    upcoming=sum(s["amount"] for s in active)
    return render_template("analytics.html",monthly=monthly,yearly=monthly*12,active_count=len(active),cancelled_count=len(subs)-len(active),upcoming=upcoming,category=category,service=service)
