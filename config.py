import os
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Lab 45: settings come from environment variables, so the same code runs on your computer and on the server.
#   GYM_ENV=production    turns on the production rules (see docs/Deployment_Checklist.md)
#   SECRET_KEY            required in production: a long random text that signs the login cookie
#   ADMIN_PASSWORD        required in production the first time: password of the first administrator
#   DATABASE_PATH         where gym.db lives (put it on a persistent disk on the server)
#   BACKUP_DIR            where backups are saved
APP_ENV = os.environ.get("GYM_ENV", "development").strip().lower()
PRODUCTION = APP_ENV == "production"

DATABASE = os.environ.get("DATABASE_PATH") or os.path.join(BASE_DIR, "database", "gym.db")
BACKUP_DIR = os.environ.get("BACKUP_DIR") or os.path.join(BASE_DIR, "backups")
LOG_DIR = os.environ.get("LOG_DIR") or os.path.join(BASE_DIR, "logs")

DEFAULT_SECRET_KEY = "change-this-later"
SECRET_KEY = os.environ.get("SECRET_KEY", DEFAULT_SECRET_KEY)
PERMANENT_SESSION_LIFETIME = timedelta(minutes=30)
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SECURE = PRODUCTION          # the login cookie is sent only over HTTPS on the server


def production_problems():
    """Things that must be fixed before the system may start in production mode."""
    problems = []
    if SECRET_KEY == DEFAULT_SECRET_KEY or len(SECRET_KEY) < 32:
        problems.append("SECRET_KEY must be set to a random text of at least 32 characters.")
    return problems
