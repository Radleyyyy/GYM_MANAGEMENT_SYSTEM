"""Lab 43: bug tracking.

One row per bug. The columns follow the six bug-fixing activities:
identify (problem, severity) -> reproduce (steps) -> root cause -> modify code (resolution)
-> retest (retest) -> document (status, fixed_in).

The table is created here (CREATE TABLE IF NOT EXISTS) so an existing gym.db gets it automatically
when the app starts; the bugs found so far are added once by ensure_seed().
"""
from database.db import get_db

MODULES = ("Members", "Plans", "Memberships", "Renewals", "Attendance", "Billing", "Payments",
           "Expiration", "Notifications", "Reports", "Dashboard", "Users and Roles",
           "Security", "Interface", "Database")
SEVERITIES = ("Low", "Medium", "High", "Critical")
STATUSES = ("Open", "In Progress", "Resolved", "Closed")
RETESTS = ("Not retested", "Passed", "Failed")

DDL = """
CREATE TABLE IF NOT EXISTS bugs (
    bug_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    bug_code   TEXT NOT NULL UNIQUE,
    module     TEXT NOT NULL,
    problem    TEXT NOT NULL,
    steps      TEXT,
    root_cause TEXT,
    severity   TEXT NOT NULL CHECK (severity IN ('Low','Medium','High','Critical')),
    resolution TEXT,
    status     TEXT NOT NULL DEFAULT 'Open' CHECK (status IN ('Open','In Progress','Resolved','Closed')),
    retest     TEXT NOT NULL DEFAULT 'Not retested' CHECK (retest IN ('Not retested','Passed','Failed')),
    found_in   TEXT,
    fixed_in   TEXT,
    reported_by TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
)"""

# (code, module, severity, problem, steps, root cause, resolution, status, retest, found_in, fixed_in)
SEED = [
    ("B001", "Interface", "Low",
     "Pages had no mobile viewport setting, so they looked tiny on a phone.",
     "Open any page on a phone or in the browser's phone view.",
     "templates/base.html had no viewport meta tag.",
     'Added <meta name="viewport"> to templates/base.html.',
     "Resolved", "Passed", "Lab 42 (UAT)", "Lab 42"),
    ("B002", "Security", "Medium",
     "A leftover test page /db-test was reachable and left a database connection open.",
     "Log in and open /db-test.",
     "The Lab 1 connection-test route was never removed after the connection worked.",
     "Removed the route from controllers/main.py.",
     "Resolved", "Passed", "Lab 42 (UAT)", "Lab 42"),
    ("B003", "Security", "High",
     "A form on another website could submit actions for a logged-in user (no CSRF protection).",
     "From a page on another site, POST to a gym URL while logged in.",
     "No check of where a POST request came from.",
     "app.py refuses a POST whose Origin or Referer is another site (403).",
     "Resolved", "Passed", "Lab 42 (UAT)", "Lab 42"),
    ("B004", "Security", "Medium",
     "No browser protection headers; private pages could be shown again from the cache after logout.",
     "Log out, then press the browser Back button.",
     "Responses carried no security or cache headers.",
     "app.py adds X-Frame-Options, X-Content-Type-Options, Referrer-Policy and Cache-Control: no-store.",
     "Resolved", "Passed", "Lab 42 (UAT)", "Lab 42"),
    ("B005", "Memberships", "Critical",
     "An unpaid pending membership could be activated by hand, and the member could then check in without paying.",
     "1) Register a membership (status pending, no payment). 2) Memberships page, click Activate. "
     "3) Attendance, check the member in: access is allowed.",
     "STATUS_RULES (Lab 11) allowed pending to active. Lab 34 later made the first payment the trigger, "
     "but the manual path was never closed.",
     "Pending can now only be cancelled. change_status refuses pending to active with a clear message. "
     "A pending membership becomes active only through its first payment or the daily job.",
     "Resolved", "Passed", "Lab 43 bug hunt", "Lab 43"),
    ("B006", "Attendance", "High",
     "A member who forgot to check out could not check in again (Already Checked In), and the dashboard kept "
     "counting that member as inside.",
     "1) Check a member in. 2) Do not check out. 3) Next day, try to check the member in again.",
     "The database allows only one open visit per member and nothing ever closed a forgotten visit.",
     "A visit open for more than 12 hours is closed automatically (attendance_model.close_stale_visits). "
     "Its duration stays empty so averages are not distorted; the history page shows Not recorded.",
     "Resolved", "Passed", "Lab 43 bug hunt", "Lab 43"),
    ("B007", "Notifications", "Medium",
     "Members who already renewed still received Please renew reminders, and a Your membership has expired "
     "notice for their old membership.",
     "1) Renew a membership that ends in 5 days. 2) Open Notifications: a 7-day reminder is created for the old membership.",
     "Reminders were created for every active, pending and expired membership, without checking for a newer one.",
     "Memberships with a later active or pending membership are skipped, and their unread reminders are marked read.",
     "Resolved", "Passed", "Lab 43 bug hunt", "Lab 43"),
    ("B008", "Reports", "Medium",
     "Records created before 8 AM Philippine time were counted on the previous day or month "
     "(new/renewed membership reports, dashboard renewals, registration date, notification time).",
     "Register a member at 6 AM: the registration date and the report date show yesterday.",
     "SQLite stores CURRENT_TIMESTAMP and date('now') in UTC, which is 8 hours behind the Philippines.",
     "Reports, dashboard and notification list convert with 'localtime'; new members get Python's local date.",
     "Resolved", "Passed", "Lab 43 bug hunt", "Lab 43"),
    ("B009", "Memberships", "Low",
     "A new membership ends on the same day of the next month (1 Jan to 1 Feb) but a renewal ends the day before "
     "(2 Feb to 1 Mar), so a first period includes one extra day.",
     "Register a 1-month membership starting 1 Jan: it ends 1 Feb. Renew it: the renewal ends 1 Mar.",
     "Two different end-date conventions: Lab 9 (start + N months) and Lab 35 (start + N months - 1 day).",
     "",
     "Open", "Not retested", "Lab 43 bug hunt", ""),
]


def ensure_table():
    conn = get_db()
    try:
        conn.execute(DDL)
        conn.commit()
    finally:
        conn.close()


def ensure_seed():
    """Create the table and add the bugs found so far (once; existing rows are never changed)."""
    ensure_table()
    conn = get_db()
    try:
        for code, module, severity, problem, steps, cause, fix, status, retest, found, fixed in SEED:
            conn.execute(
                """INSERT OR IGNORE INTO bugs (bug_code, module, severity, problem, steps, root_cause,
                       resolution, status, retest, found_in, fixed_in, reported_by)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,'Radley')""",
                (code, module, severity, problem, steps, cause, fix, status, retest, found, fixed))
        conn.commit()
    finally:
        conn.close()


def next_code(conn):
    row = conn.execute("SELECT MAX(CAST(substr(bug_code, 2) AS INTEGER)) FROM bugs").fetchone()
    return f"B{(row[0] or 0) + 1:03d}"


def list_bugs(q="", status="", severity="", module=""):
    sql = "SELECT * FROM bugs WHERE 1=1"
    params = []
    if q:
        like = f"%{q}%"
        sql += " AND (bug_code LIKE ? OR problem LIKE ? OR resolution LIKE ? OR root_cause LIKE ?)"
        params += [like] * 4
    for column, value in (("status", status), ("severity", severity), ("module", module)):
        if value:
            sql += f" AND {column} = ?"
            params.append(value)
    # unresolved first, then the most severe, then the newest
    sql += """ ORDER BY CASE WHEN status IN ('Open','In Progress') THEN 0 ELSE 1 END,
                        CASE severity WHEN 'Critical' THEN 0 WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END,
                        bug_id DESC"""
    conn = get_db()
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return rows


def counts():
    """{'total': n, 'by_status': {...}, 'by_severity': {...}} over all bugs."""
    conn = get_db()
    by_status = {s: 0 for s in STATUSES}
    by_severity = {s: 0 for s in SEVERITIES}
    for r in conn.execute("SELECT status, COUNT(*) n FROM bugs GROUP BY status"):
        by_status[r["status"]] = r["n"]
    for r in conn.execute("SELECT severity, COUNT(*) n FROM bugs WHERE status IN ('Open','In Progress') "
                          "GROUP BY severity"):
        by_severity[r["severity"]] = r["n"]
    conn.close()
    return {"total": sum(by_status.values()), "by_status": by_status, "by_severity": by_severity}


def get_bug(bug_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM bugs WHERE bug_id = ?", (bug_id,)).fetchone()
    conn.close()
    return row


FIELDS = ("module", "severity", "problem", "steps", "root_cause", "resolution",
          "status", "retest", "found_in", "fixed_in")


def validate(f):
    """Returns a list of error messages (empty when the form is fine)."""
    errors = []
    if not f["problem"]:
        errors.append("Problem is required.")
    elif len(f["problem"]) > 400:
        errors.append("Problem must be 400 characters or fewer.")
    if f["module"] not in MODULES:
        errors.append("Please select a valid module.")
    if f["severity"] not in SEVERITIES:
        errors.append("Please select a valid severity.")
    if f["status"] not in STATUSES:
        errors.append("Please select a valid status.")
    if f["retest"] not in RETESTS:
        errors.append("Please select a valid retest result.")
    for key in ("steps", "root_cause", "resolution"):
        if len(f[key]) > 1500:
            errors.append(f"{key.replace('_', ' ').capitalize()} must be 1500 characters or fewer.")
    for key in ("found_in", "fixed_in"):
        if len(f[key]) > 60:
            errors.append(f"{key.replace('_', ' ').capitalize()} must be 60 characters or fewer.")
    if f["status"] in ("Resolved", "Closed"):
        if not f["resolution"]:
            errors.append("Describe the resolution before marking a bug Resolved or Closed.")
        if f["retest"] != "Passed":
            errors.append("A bug can be Resolved or Closed only after the retest Passed.")
    return errors


def create_bug(f, reported_by):
    conn = get_db()
    try:
        conn.execute("BEGIN IMMEDIATE")
        code = next_code(conn)
        cur = conn.execute(
            """INSERT INTO bugs (bug_code, module, severity, problem, steps, root_cause, resolution,
                   status, retest, found_in, fixed_in, reported_by) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (code, f["module"], f["severity"], f["problem"], f["steps"], f["root_cause"], f["resolution"],
             f["status"], f["retest"], f["found_in"], f["fixed_in"], reported_by))
        conn.commit()
        return cur.lastrowid, code
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_bug(bug_id, f):
    conn = get_db()
    try:
        conn.execute(
            """UPDATE bugs SET module=?, severity=?, problem=?, steps=?, root_cause=?, resolution=?,
                   status=?, retest=?, found_in=?, fixed_in=?, updated_at=CURRENT_TIMESTAMP
               WHERE bug_id=?""",
            (f["module"], f["severity"], f["problem"], f["steps"], f["root_cause"], f["resolution"],
             f["status"], f["retest"], f["found_in"], f["fixed_in"], bug_id))
        conn.commit()
    finally:
        conn.close()
