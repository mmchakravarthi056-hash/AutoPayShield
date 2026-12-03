"""Create and run the AutoPayShield Flask application."""
import os
from datetime import date
from flask import Flask, redirect, url_for
from config import DATABASE_PATH, SECRET_KEY
from utils.database import init_db, close_db
from blueprints.auth import bp as auth_bp
from blueprints.dashboard import bp as dashboard_bp
from blueprints.subscriptions import bp as subscriptions_bp
from blueprints.reminders import bp as notifications_bp
from blueprints.payments import bp as payments_bp
from blueprints.analytics import bp as analytics_bp
from blueprints.history import bp as history_bp
from blueprints.settings import bp as settings_bp


def create_app():
    app = Flask(__name__)
    app.config.update(SECRET_KEY=SECRET_KEY, DATABASE_PATH=DATABASE_PATH)
    @app.context_processor
    def inject_template_values():
        return {"now_label": date.today().strftime("%A, %B %d, %Y"), "today": date.today().isoformat()}
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(subscriptions_bp)
    app.register_blueprint(notifications_bp)
    app.register_blueprint(payments_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(history_bp)
    app.register_blueprint(settings_bp)
    app.teardown_appcontext(close_db)
    with app.app_context():
        init_db()
    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
