"""Application settings for AutoPayShield."""
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, "database", "autopayshield.db")
SECRET_KEY = os.environ.get("AUTOPAYSHIELD_SECRET", "change-this-local-development-key")
REMINDER_DAYS = [7, 3, 1, 0]
