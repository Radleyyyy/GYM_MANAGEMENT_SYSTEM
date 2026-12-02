from flask import Flask
import config
from controllers.main import main_bp
from controllers.members import members_bp
from controllers.plans import plans_bp
from controllers.memberships import memberships_bp
from controllers.renewals import renewals_bp
from controllers.attendance import attendance_bp
from controllers.billing import billing_bp
from controllers.payments import payments_bp
from controllers.courses import courses_bp
from controllers.expiration import expiration_bp
from controllers.notifications import notifications_bp
from controllers.bugs import bugs_bp
from controllers.backup import backup_bp
from controllers.reports import reports_bp
from controllers.auth import auth_bp, load_user_and_protect, inject_permissions, forbidden
from controllers.users import users_bp
from controllers.errors import register_error_handlers


import os
from init_db import init_db

# Lab 45: production mode refuses to start with unsafe settings
if config.PRODUCTION and config.production_problems():
    raise RuntimeError("Cannot start in production mode: " + " ".join(config.production_problems()))

os.makedirs(os.path.dirname(config.DATABASE), exist_ok=True)
if not os.path.exists(config.DATABASE):
    init_db().close()

app = Flask(__name__)
app.config.from_object(config)

from models import user_model
user_model.ensure_default_admin()
if not config.PRODUCTION:
    user_model.ensure_demo_users()      # the demo accounts (password123) exist only in development

# Lab 43: the bug tracker table is created (and the known bugs added) on every start
from models import bug_model
bug_model.ensure_seed()

# Lab 30: every request must pass the login check first
app.before_request(load_user_and_protect)
app.context_processor(inject_permissions)
app.register_error_handler(403, forbidden)
register_error_handlers(app)

_last_run = {"date": None}


@app.before_request
def auto_update_expirations():
    # Lab 23: run the automatic expiration processing once per day
    from datetime import date
    from models import expiration_model, notification_model
    if _last_run["date"] != date.today():
        try:
            expiration_model.update_statuses()
            notification_model.generate_notifications()
            _last_run["date"] = date.today()
        except Exception:
            # The daily update must never block the page the user asked for; try again next request
            app.logger.exception("Daily expiration update failed")



@app.before_request
def close_forgotten_visits():
    # Lab 43 (B006): visits left open for more than 12 hours are closed before any page shows them
    from models import attendance_model
    try:
        attendance_model.close_stale_visits()
    except Exception:
        app.logger.exception("Closing forgotten visits failed")      # never block the page the user asked for


@app.before_request
def block_cross_site_posts():
    # Lab 42: simple CSRF defence - a POST must come from this same site (when the browser says where it came from)
    from urllib.parse import urlparse
    from flask import request, abort
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        source = request.headers.get("Origin") or request.headers.get("Referer")
        if source and urlparse(source).netloc != request.host:
            abort(403)


@app.after_request
def add_security_headers(response):
    # Lab 42: browser-side protections; private pages must not be kept in the browser cache
    from flask import request
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "same-origin")
    if request.endpoint != "static":
        response.headers["Cache-Control"] = "no-store"
    return response


app.register_blueprint(auth_bp)
app.register_blueprint(main_bp)
app.register_blueprint(members_bp)
app.register_blueprint(plans_bp)
app.register_blueprint(memberships_bp)
app.register_blueprint(renewals_bp)
app.register_blueprint(attendance_bp)
app.register_blueprint(billing_bp)
app.register_blueprint(payments_bp)
app.register_blueprint(courses_bp)
app.register_blueprint(expiration_bp)
app.register_blueprint(notifications_bp)
app.register_blueprint(reports_bp)
app.register_blueprint(bugs_bp)
app.register_blueprint(backup_bp)
app.register_blueprint(users_bp)

if __name__ == "__main__":
    app.run(debug=not config.PRODUCTION)
