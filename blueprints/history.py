"""Payment decision history, clearly marked as non-bank-confirmed."""
from flask import Blueprint, render_template, request, session
from utils.auth_utils import login_required
from utils.database import get_db

bp=Blueprint("history",__name__)


@bp.route("/history")
@login_required
def index():
    uid=session["user_id"]; q=request.args.get("q","").strip(); status=request.args.get("status","")
    sql="SELECT * FROM payment_decisions WHERE user_id=?"; params=[uid]
    if q: sql+=" AND subscription_name LIKE ?"; params.append(f"%{q}%")
    if status in ("Approved","Rejected","Postponed"): sql+=" AND decision=?"; params.append(status)
    rows=get_db().execute(sql+" ORDER BY created_at DESC",params).fetchall()
    return render_template("history.html",decisions=rows,q=q,status=status)
