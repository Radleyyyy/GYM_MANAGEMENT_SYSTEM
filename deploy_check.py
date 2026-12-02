"""Lab 45, Part A: deployment checklist, checked by the computer.

  python deploy_check.py

Run it on the machine that will host the system (with the same environment variables the server will use).
It checks the production database, application configuration, user accounts, security settings, backup,
required libraries and application assets, and ends with PASS, WARN (fix before going live) or FAIL (must fix).
Exit code 0 = no FAIL.
"""
import importlib.util
import os
import re
import sqlite3
import sys

import config


def run_checks():
    results = []

    def add(area, check, status, detail):
        results.append({"area": area, "check": check, "status": status, "detail": detail})

    prod = config.PRODUCTION
    strict = "FAIL" if prod else "WARN"          # things that only matter in production

    # ---- application configuration
    add("Configuration", "Production mode (GYM_ENV=production)", "PASS" if prod else "WARN",
        "production mode is on" if prod else "development mode: debug is on and demo accounts exist. Set GYM_ENV=production on the server.")
    key_problems = config.production_problems()
    add("Configuration", "SECRET_KEY is long, random and not the default", strict if key_problems else "PASS",
        " ".join(key_problems) if key_problems else "SECRET_KEY is set")
    add("Configuration", "Login cookie is HTTPS-only", "PASS" if config.SESSION_COOKIE_SECURE else strict,
        "cookie is secure" if config.SESSION_COOKIE_SECURE else "turned on automatically by GYM_ENV=production")
    add("Configuration", "Login cookie is HttpOnly and SameSite", "PASS" if config.SESSION_COOKIE_HTTPONLY and config.SESSION_COOKIE_SAMESITE else "FAIL",
        f"HttpOnly={config.SESSION_COOKIE_HTTPONLY}, SameSite={config.SESSION_COOKIE_SAMESITE}")
    add("Configuration", "Session ends after inactivity", "PASS" if config.PERMANENT_SESSION_LIFETIME.total_seconds() <= 3600 else "WARN",
        f"{int(config.PERMANENT_SESSION_LIFETIME.total_seconds() // 60)} minutes")

    # ---- required libraries
    for module, name, needed_here in (("flask", "Flask", True), ("werkzeug", "Werkzeug", True), ("gunicorn", "gunicorn (web server)", False)):
        found = importlib.util.find_spec(module) is not None
        add("Libraries", f"{name} installed", "PASS" if found else ("FAIL" if needed_here else "WARN"),
            "installed" if found else ("run: pip install -r requirements.txt" if needed_here else "not installed here; the server installs it from requirements.txt (gunicorn does not run on Windows)"))
    req = open(os.path.join(config.BASE_DIR, "requirements.txt"), encoding="utf-8").read().lower() if os.path.exists(
        os.path.join(config.BASE_DIR, "requirements.txt")) else ""
    missing = [lib for lib in ("flask", "gunicorn") if lib not in req]
    add("Libraries", "requirements.txt lists Flask and gunicorn", "FAIL" if missing else "PASS",
        "missing: " + ", ".join(missing) if missing else "both listed")

    # ---- the application starts (this also creates the database on the very first start)
    try:
        from app import app
    except Exception as e:
        add("Application", "The application starts", "FAIL", f"{type(e).__name__}: {e}")
        return results
    add("Application", "The application starts", "PASS", "app loaded without errors")

    # ---- production database
    db_ok = os.path.exists(config.DATABASE)
    add("Database", "Database file exists", "PASS" if db_ok else "FAIL", config.DATABASE if db_ok else "gym.db not found (start the app once to create it)")
    if db_ok:
        from models import backup_model
        check = backup_model.check_database(config.DATABASE)
        add("Database", "Integrity check, required tables, no broken links", "PASS" if check["ok"] else "FAIL",
            "database is healthy" if check["ok"] else " ".join(check["problems"]))
        folder = os.path.dirname(config.DATABASE)
        add("Database", "Database folder is writable", "PASS" if os.access(folder, os.W_OK) else "FAIL", folder)
        conn = sqlite3.connect(config.DATABASE)
        try:
            members = conn.execute("SELECT COUNT(*) FROM members WHERE member_number LIKE 'GYM-000_' AND email LIKE '%@example.com'").fetchone()[0]
        finally:
            conn.close()
        add("Database", "No leftover demo or test members", "PASS" if members == 0 else strict,
            "none found" if members == 0 else f"{members} demo-looking member(s) (@example.com). A production database starts empty.")

    # ---- user accounts
    if db_ok:
        from werkzeug.security import check_password_hash
        from models import user_model
        conn = sqlite3.connect(config.DATABASE)
        conn.row_factory = sqlite3.Row
        try:
            users = conn.execute("SELECT username, password_hash, role, status FROM users").fetchall()
        finally:
            conn.close()
        admins = [u for u in users if u["role"] == "Administrator" and u["status"] == "active"]
        add("Accounts", "At least one active Administrator", "PASS" if admins else "FAIL", f"{len(admins)} active administrator(s)")
        weak = [u["username"] for u in users if any(check_password_hash(u["password_hash"], p) for p in ("admin123", "password123"))]
        add("Accounts", "No account still uses a default password", strict if weak else "PASS",
            ("still default: " + ", ".join(weak) + ". Change them under Users > Reset Password.") if weak else "no default passwords")
        demo = [u["username"] for u in users if u["username"] in {d[0] for d in user_model.DEMO_USERS}]
        add("Accounts", "Demo accounts removed", strict if demo else "PASS",
            ("demo accounts present: " + ", ".join(demo) + ". Create real accounts under Users, then set the demo accounts Inactive (Users > Edit).") if demo else "no demo accounts")

    # ---- security settings (checked on the running app, in this process)
    client = app.test_client()
    h = client.get("/health", base_url="https://localhost" if prod else "http://localhost")
    headers = h.headers
    add("Security", "Debug mode is off when served", "PASS" if not app.debug else "FAIL", "debug off")
    add("Security", "Browser protection headers", "PASS" if headers.get("X-Frame-Options") == "DENY" and headers.get("X-Content-Type-Options") == "nosniff"
        and headers.get("Cache-Control") == "no-store" else "FAIL", "X-Frame-Options, X-Content-Type-Options, Cache-Control present")
    anon = client.get("/members/")
    add("Security", "Pages need a login", "PASS" if anon.status_code == 302 and "/login" in anon.headers.get("Location", "") else "FAIL", "anonymous visit goes to the login page")
    cross = client.post("/login", headers={"Origin": "http://evil.example"}, data={"username": "x", "password": "y"})
    add("Security", "Cross-site form posts are refused", "PASS" if cross.status_code == 403 else "FAIL", f"status {cross.status_code}")
    missing = client.get("/db-test")
    add("Security", "No leftover test pages", "PASS" if missing.status_code in (302, 404) else "FAIL", "/db-test is gone")
    notfound = client.get("/no-such-page-xyz")
    add("Security", "Errors show no technical details", "PASS" if b"Traceback" not in notfound.data else "FAIL", "friendly error page")
    add("Security", "Health check answers", "PASS" if h.status_code == 200 else "FAIL", f"/health returned {h.status_code}")

    # ---- backup
    from models import backup_model
    backups = [b for b in backup_model.list_backups() if b["ok"]]
    add("Backup", "A valid backup exists", "PASS" if backups else "WARN",
        f"latest: {backups[0]['name']}" if backups else "none yet. Log in as admin, open Backup & Recovery, click Create Backup Now.")
    add("Backup", "Backup folder is writable", "PASS" if os.access(backup_model.backup_dir(), os.W_OK) else "FAIL", config.BACKUP_DIR)
    os.makedirs(config.LOG_DIR, exist_ok=True)
    add("Backup", "Log folder is writable", "PASS" if os.access(config.LOG_DIR, os.W_OK) else "FAIL", config.LOG_DIR)

    # ---- application assets
    for rel in ("static/style.css", "database/schema.sql", "requirements.txt"):
        add("Assets", f"{rel} present", "PASS" if os.path.exists(os.path.join(config.BASE_DIR, rel)) else "FAIL", rel)
    bad = []
    tdir = os.path.join(config.BASE_DIR, "templates")
    for name in sorted(os.listdir(tdir)):
        if name.endswith(".html"):
            try:
                app.jinja_env.get_template(name)
            except Exception as e:                       # a template with an error would break a page
                bad.append(f"{name}: {e}")
    add("Assets", "All page templates load", "FAIL" if bad else "PASS", "; ".join(bad) if bad else f"{len(os.listdir(tdir))} templates compiled")
    refs = set()
    for name in os.listdir(tdir):
        refs.update(re.findall(r"filename='([^']+)'", open(os.path.join(tdir, name), encoding="utf-8").read()))
    lost = [r for r in refs if not os.path.exists(os.path.join(config.BASE_DIR, "static", r))]
    add("Assets", "Every static file used by a page exists", "FAIL" if lost else "PASS", ("missing: " + ", ".join(lost)) if lost else f"{len(refs)} file(s) referenced, all present")
    return results


def main():
    results = run_checks()
    width = max(len(r["check"]) for r in results)
    area = None
    for r in results:
        if r["area"] != area:
            area = r["area"]
            print(f"\n[{area}]")
        print(f"  {r['status']:<4}  {r['check']:<{width}}  {r['detail']}")
    counts = {s: sum(r["status"] == s for r in results) for s in ("PASS", "WARN", "FAIL")}
    print(f"\n{counts['PASS']} passed, {counts['WARN']} warning(s), {counts['FAIL']} failure(s).")
    if counts["FAIL"]:
        print("NOT READY: fix every FAIL before deploying.")
    elif counts["WARN"]:
        print("Almost ready: fix the warnings before real use.")
    else:
        print("READY TO DEPLOY.")
    return 1 if counts["FAIL"] else 0


if __name__ == "__main__":
    sys.exit(main())
