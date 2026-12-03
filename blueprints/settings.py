"""Profile, password, and reminder preferences."""
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from werkzeug.security import check_password_hash, generate_password_hash
from utils.auth_utils import login_required
from utils.database import get_db

bp=Blueprint("settings",__name__,url_prefix="/settings")


@bp.route("",methods=["GET","POST"])
@login_required
def index():
    db=get_db(); uid=session["user_id"]; user=db.execute("SELECT * FROM users WHERE id=?",(uid,)).fetchone()
    if request.method=="POST":
        action=request.form.get("action")
        if action=="profile":
            name=request.form.get("name","").strip()
            try: days=int(request.form.get("default_reminder_days","3"))
            except ValueError: days=-1
            if not 2<=len(name)<=80 or not 0<=days<=90: flash("Enter a valid name and reminder value (0 to 90).","danger")
            else:
                enabled=1 if request.form.get("browser_notifications")=="on" else 0
                db.execute("UPDATE users SET name=?,default_reminder_days=?,browser_notifications=? WHERE id=?",(name,days,enabled,uid))
                session["user_name"]=name; db.commit(); flash("Settings saved.","success")
        elif action=="password":
            old=request.form.get("current_password",""); new=request.form.get("new_password","")
            if not check_password_hash(user["password_hash"],old): flash("Current password is incorrect.","danger")
            elif len(new)<8: flash("New password must have at least 8 characters.","danger")
            else:
                db.execute("UPDATE users SET password_hash=? WHERE id=?",(generate_password_hash(new),uid)); db.commit(); flash("Password changed.","success")
        return redirect(url_for("settings.index"))
    return render_template("settings.html",user=user)
