from datetime import datetime, timedelta
from werkzeug.security import check_password_hash, generate_password_hash
from database.db import get_db

MAX_ATTEMPTS = 5
LOCK_MINUTES = 5
_failures = {}  # username -> {"count": int, "locked_until": datetime | None}


ROLES = ("Administrator", "Gym Manager", "Receptionist", "Cashier", "Trainer", "Report Officer")
MIN_PASSWORD_LENGTH = 8
WEAK_PASSWORDS = {"admin123", "password123", "password", "12345678", "123456789", "qwerty123", "letmein123", "gympro123"}


def password_problem(password, username=""):
    """Lab 45: None if the password is acceptable, otherwise a message."""
    if len(password) < MIN_PASSWORD_LENGTH:
        return f"The password must be at least {MIN_PASSWORD_LENGTH} characters."
    if password.lower() in WEAK_PASSWORDS or (username and password.lower() == username.lower()):
        return "That password is too easy to guess. Choose another."
    if password.isdigit() or password.isalpha():
        return "Use a mix of letters and numbers."
    return None


def first_admin_password():
    """Production: the first administrator's password comes from the ADMIN_PASSWORD environment variable."""
    import os
    password = os.environ.get("ADMIN_PASSWORD", "")
    problem = password_problem(password, "admin") if password else "ADMIN_PASSWORD is not set."
    if problem:
        raise RuntimeError("Cannot create the first administrator: " + problem +
                           " Set ADMIN_PASSWORD (8+ characters, letters and numbers) and start again.")
    return password


def ensure_default_admin():
    # Safety net: make sure at least one account exists so login is possible
    import config
    conn = get_db()
    try:
        if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0:
            password = first_admin_password() if config.PRODUCTION else "admin123"
            conn.execute(
                "INSERT INTO users (username, password_hash, full_name, role) VALUES (?,?,?,?)",
                ("admin", generate_password_hash(password), "System Administrator", "Administrator"),
            )
            conn.commit()
    finally:
        conn.close()


DEMO_USERS = [
    ("manager", "Gym Manager", "Gym Manager"),
    ("reception", "Front Desk Receptionist", "Receptionist"),
    ("cashier", "Gym Cashier", "Cashier"),
    ("trainer", "Gym Trainer", "Trainer"),
    ("reports", "Report Officer", "Report Officer"),
]


def ensure_demo_users():
    # Lab 31: one demo account per role (password: password123), added only if missing
    conn = get_db()
    try:
        for username, full_name, role in DEMO_USERS:
            conn.execute(
                "INSERT OR IGNORE INTO users (username, password_hash, full_name, role) VALUES (?,?,?,?)",
                (username, generate_password_hash("password123"), full_name, role),
            )
        conn.commit()
    finally:
        conn.close()


def get_user(user_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
    conn.close()
    return row


def get_by_username(username):
    conn = get_db()
    row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()
    return row


def locked_minutes(username):
    info = _failures.get(username)
    if info and info["locked_until"] and info["locked_until"] > datetime.now():
        return int((info["locked_until"] - datetime.now()).total_seconds() // 60) + 1
    return 0


def _record_failure(username):
    info = _failures.setdefault(username, {"count": 0, "locked_until": None})
    if info["locked_until"] and info["locked_until"] <= datetime.now():
        info["count"], info["locked_until"] = 0, None
    info["count"] += 1
    if info["count"] >= MAX_ATTEMPTS:
        info["locked_until"] = datetime.now() + timedelta(minutes=LOCK_MINUTES)


def authenticate(username, password):
    """Return (user_row, error_message). Error is generic to avoid leaking which part was wrong."""
    key = username.lower()
    mins = locked_minutes(key)
    if mins:
        return None, f"Too many failed attempts. Try again in {mins} minute(s)."
    user = get_by_username(username)
    if user is None or not check_password_hash(user["password_hash"], password):
        _record_failure(key)
        return None, "Invalid username or password."
    if user["status"] != "active":
        return None, "This account is inactive. Contact the administrator."
    _failures.pop(key, None)
    return user, None


# ------------------------------------------------------------------------------------------------
# Lab 45: user management
# ------------------------------------------------------------------------------------------------
def list_users():
    conn = get_db()
    rows = conn.execute("SELECT user_id, username, full_name, role, status, created_at FROM users "
                        "ORDER BY CASE status WHEN 'active' THEN 0 ELSE 1 END, username").fetchall()
    conn.close()
    return rows


def count_active_admins(conn, excluding=None):
    sql = "SELECT COUNT(*) FROM users WHERE role = 'Administrator' AND status = 'active'"
    params = ()
    if excluding is not None:
        sql += " AND user_id != ?"
        params = (excluding,)
    return conn.execute(sql, params).fetchone()[0]


def validate_new_user(form):
    errors = []
    username = form["username"]
    if not (3 <= len(username) <= 30) or not username.replace("_", "").replace(".", "").isalnum():
        errors.append("Username must be 3-30 letters, numbers, dots or underscores.")
    if not form["full_name"] or len(form["full_name"]) > 80:
        errors.append("Full name is required (80 characters or fewer).")
    if form["role"] not in ROLES:
        errors.append("Please select a valid role.")
    problem = password_problem(form["password"], username)
    if problem:
        errors.append(problem)
    if form["password"] != form["confirm"]:
        errors.append("The two passwords do not match.")
    return errors


def create_user(form):
    """Returns (user_id, error)."""
    errors = validate_new_user(form)
    if errors:
        return None, " ".join(errors)
    conn = get_db()
    try:
        if conn.execute("SELECT 1 FROM users WHERE lower(username) = lower(?)", (form["username"],)).fetchone():
            return None, "That username is already used."
        cur = conn.execute("INSERT INTO users (username, password_hash, full_name, role) VALUES (?,?,?,?)",
                           (form["username"], generate_password_hash(form["password"]), form["full_name"], form["role"]))
        conn.commit()
        return cur.lastrowid, None
    finally:
        conn.close()


def update_user(user_id, full_name, role, status, acting_user_id):
    """Change name, role and status. Returns an error message or None.
    The last active administrator cannot be demoted or deactivated, and you cannot deactivate yourself."""
    if not full_name or len(full_name) > 80:
        return "Full name is required (80 characters or fewer)."
    if role not in ROLES:
        return "Please select a valid role."
    if status not in ("active", "inactive"):
        return "Please select a valid status."
    conn = get_db()
    try:
        user = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
        if user is None:
            return "User not found."
        if user_id == acting_user_id and status != "active":
            return "You cannot deactivate your own account."
        loses_admin = user["role"] == "Administrator" and user["status"] == "active" and \
            (role != "Administrator" or status != "active")
        if loses_admin and count_active_admins(conn, excluding=user_id) == 0:
            return "There must always be at least one active Administrator."
        conn.execute("UPDATE users SET full_name = ?, role = ?, status = ? WHERE user_id = ?",
                     (full_name, role, status, user_id))
        conn.commit()
        return None
    finally:
        conn.close()


def set_password(user_id, new_password, confirm):
    """Administrator resets a password. Returns an error message or None."""
    user = get_user(user_id)
    if user is None:
        return "User not found."
    problem = password_problem(new_password, user["username"])
    if problem:
        return problem
    if new_password != confirm:
        return "The two passwords do not match."
    conn = get_db()
    try:
        conn.execute("UPDATE users SET password_hash = ? WHERE user_id = ?", (generate_password_hash(new_password), user_id))
        conn.commit()
    finally:
        conn.close()
    _failures.pop(user["username"].lower(), None)       # a reset also clears a lock-out
    return None


def change_own_password(user_id, current, new_password, confirm):
    """A user changes their own password. Returns an error message or None."""
    user = get_user(user_id)
    if user is None or not check_password_hash(user["password_hash"], current):
        return "The current password is not correct."
    if new_password == current:
        return "The new password must be different from the current one."
    return set_password(user_id, new_password, confirm)
