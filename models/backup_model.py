"""Lab 44: database backup and recovery.

A backup is a complete, consistent copy of gym.db made with SQLite's own backup API (safe while the
system is running). Restoring copies a backup back over gym.db, after saving the current database
as a "prerestore" safety backup, so a restore can always be undone.

File names:  gym_backup_YYYYMMDD_HHMMSS.db      (made by you)
             gym_prerestore_YYYYMMDD_HHMMSS.db  (made automatically before a restore)
"""
import hashlib
import os
import re
import shutil
import sqlite3
import tempfile
import time
from datetime import date, datetime, timedelta
from pathlib import Path

import config

# The five tables the lab checks, in the order they are verified
CORE_TABLES = ("members", "memberships", "payments", "attendance", "expiration_records")
REQUIRED_TABLES = CORE_TABLES + ("users", "membership_plans")
NAME_RE = re.compile(r"^gym_(backup|prerestore)_(\d{8})_(\d{6})(_\d+)?\.db$")


class BackupError(Exception):
    """A backup problem the user should read (never a traceback)."""


def backup_dir():
    os.makedirs(config.BACKUP_DIR, exist_ok=True)
    return config.BACKUP_DIR


def resolve(name):
    """Backup file name -> full path. Only names this module made are accepted (no folders, no '..')."""
    if not isinstance(name, str) or not NAME_RE.match(name):
        raise BackupError("That is not a backup file name.")
    path = os.path.join(backup_dir(), name)
    if not os.path.isfile(path):
        raise BackupError("Backup file not found.")
    return path


def _open_readonly(path):
    return sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)


def table_counts(conn, tables=CORE_TABLES):
    counts = {}
    for t in tables:
        try:
            counts[t] = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        except sqlite3.DatabaseError:
            counts[t] = None
    return counts


def check_database(path):
    """Is this file a healthy gym database? -> {'ok': bool, 'problems': [...], 'counts': {...}}"""
    problems, counts = [], {t: None for t in CORE_TABLES}
    try:
        conn = _open_readonly(path)
        try:
            if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                problems.append("The file is damaged (integrity check failed).")
            names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
            missing = [t for t in REQUIRED_TABLES if t not in names]
            if missing:
                problems.append("Missing tables: " + ", ".join(missing) + ".")
            else:
                counts = table_counts(conn)
                if conn.execute("PRAGMA foreign_key_check").fetchall():
                    problems.append("Some records point to records that do not exist.")
        finally:
            conn.close()
    except (sqlite3.DatabaseError, OSError):
        problems.append("The file is not a valid SQLite database.")
    return {"ok": not problems, "problems": problems, "counts": counts}


def _copy_db(source_path, dest_path):
    """Consistent copy of one SQLite database over another (SQLite backup API)."""
    src = sqlite3.connect(source_path, timeout=15)
    try:
        dest = sqlite3.connect(dest_path, timeout=15)
        try:
            src.backup(dest)
        finally:
            dest.close()
    finally:
        src.close()


def _new_name(kind, directory):
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    name, n = f"gym_{kind}_{stamp}.db", 0
    while os.path.exists(os.path.join(directory, name)):
        n += 1
        name = f"gym_{kind}_{stamp}_{n}.db"
    return name


def create_backup(kind="backup", source=None, dest_dir=None):
    """Make a complete backup. Returns the file name. The copy is checked before it is kept."""
    source = source or config.DATABASE
    dest_dir = dest_dir or backup_dir()
    os.makedirs(dest_dir, exist_ok=True)
    name = _new_name(kind, dest_dir)
    final = os.path.join(dest_dir, name)
    partial = final + ".part"
    try:
        _copy_db(source, partial)
        check = check_database(partial)
        if not check["ok"]:
            raise BackupError("The backup was not saved: " + " ".join(check["problems"]))
        os.replace(partial, final)
    except sqlite3.Error as e:
        raise BackupError(f"The backup could not be made ({e}).")
    finally:
        if os.path.exists(partial):
            os.remove(partial)
    return name


def _parse_time(name):
    m = NAME_RE.match(name)
    return datetime.strptime(m.group(2) + m.group(3), "%Y%m%d%H%M%S")


def list_backups():
    """Newest first: name, kind, created, size_kb, counts, ok, problems."""
    rows = []
    for name in os.listdir(backup_dir()):
        m = NAME_RE.match(name)
        if not m:
            continue
        path = os.path.join(backup_dir(), name)
        check = check_database(path)
        rows.append({"name": name, "kind": "Before restore" if m.group(1) == "prerestore" else "Backup",
                     "created": _parse_time(name), "size_kb": max(1, round(os.path.getsize(path) / 1024)),
                     "counts": check["counts"], "ok": check["ok"], "problems": check["problems"]})
    rows.sort(key=lambda r: (r["created"], r["name"]), reverse=True)
    return rows


def current_counts():
    conn = sqlite3.connect(config.DATABASE)
    try:
        return table_counts(conn)
    finally:
        conn.close()


def restore_backup(name):
    """Replace the live database with a backup. The current database is saved first.
    Returns {'restored', 'safety', 'counts'}."""
    path = resolve(name)
    check = check_database(path)
    if not check["ok"]:
        raise BackupError("This backup cannot be restored: " + " ".join(check["problems"]))
    safety = create_backup("prerestore")
    try:
        _copy_db(path, config.DATABASE)
    except sqlite3.Error as e:
        raise BackupError(f"The restore failed ({e}). Your data is unchanged; the safety copy is {safety}.")
    after = check_database(config.DATABASE)
    if not after["ok"]:
        raise BackupError("The restored database failed its check. Restore " + safety + " to go back. "
                          + " ".join(after["problems"]))
    try:                                   # an older backup has no bug tracker table
        from models import bug_model
        bug_model.ensure_seed()
    except Exception:
        pass
    return {"restored": name, "safety": safety, "counts": after["counts"]}


# ------------------------------------------------------------------------------------------------
# Recovery drill: the whole lab procedure on a temporary copy, so real data is never touched
# ------------------------------------------------------------------------------------------------
def _fingerprint(conn, table):
    """(row count, SHA-256 of every row) - equal fingerprints mean identical data."""
    digest = hashlib.sha256()
    count = 0
    for row in conn.execute(f"SELECT * FROM {table} ORDER BY 1"):
        digest.update(repr(tuple(row)).encode("utf-8"))
        count += 1
    return count, digest.hexdigest()[:12]


def _add_sample_data(conn):
    """3 members, 3 memberships, 3 payments, 2 visits. Returns what the verification should find."""
    today = date.today()
    plan = conn.execute("SELECT plan_id, price FROM membership_plans ORDER BY plan_id LIMIT 1").fetchone()
    method = conn.execute("SELECT method_id FROM payment_methods ORDER BY method_id LIMIT 1").fetchone()
    if plan is None or method is None:
        raise BackupError("The drill needs at least one membership plan and one payment method.")
    price = float(plan[1])
    members = []
    for i, (first, last, gender) in enumerate((("Drill", "Alpha", "Male"), ("Drill", "Bravo", "Female"),
                                               ("Drill", "Charlie", "Other")), start=1):
        members.append(conn.execute(
            """INSERT INTO members (member_number, first_name, last_name, gender, date_of_birth,
                   contact_number, email, registration_date) VALUES (?,?,?,?,?,?,?,?)""",
            (f"DRILL-{i:03d}", first, last, gender, "2000-01-01", f"0999000000{i}",
             f"drill{i}@drill.invalid", today.isoformat())).lastrowid)
    end = (today + timedelta(days=30)).isoformat()
    memberships = []
    for member_id, status in zip(members, ("active", "active", "pending")):
        ms = conn.execute(
            """INSERT INTO memberships (member_id, plan_id, start_date, end_date, membership_fee, status)
               VALUES (?,?,?,?,?,?)""", (member_id, plan[0], today.isoformat(), end, price, status)).lastrowid
        conn.execute("INSERT INTO expiration_records (membership_id, expiration_date, expiry_status) "
                     "VALUES (?,?,'active')", (ms, end))
        memberships.append(ms)
    paid = [price, round(price / 2, 2)]
    for i, (member_id, ms, amount) in enumerate(zip(members, memberships, paid), start=1):
        conn.execute(
            """INSERT INTO payments (payment_number, member_id, membership_id, method_id, payment_date, plan_price,
                   amount_due, amount_paid, balance, payment_status) VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (f"DRILL-PAY-{i:03d}", member_id, ms, method[0], today.isoformat(), price, price, amount,
             round(price - amount, 2), "paid" if amount == price else "partial"))
    for member_id, ms, minutes in ((members[0], memberships[0], 60), (members[1], memberships[1], 45)):
        start = datetime.now().replace(microsecond=0) - timedelta(hours=3)
        conn.execute("INSERT INTO attendance (member_id, membership_id, check_in_time, check_out_time, "
                     "duration_minutes) VALUES (?,?,?,?,?)",
                     (member_id, ms, start.strftime("%Y-%m-%d %H:%M:%S"),
                      (start + timedelta(minutes=minutes)).strftime("%Y-%m-%d %H:%M:%S"), minutes))
    conn.commit()
    return {"paid_total": round(sum(paid), 2), "minutes": (60, 45), "statuses": ("active", "active", "pending")}


def _sample_checks(conn, expected):
    """What a person would look for after a recovery: the sample records themselves."""
    q = lambda sql: conn.execute(sql).fetchall()      # noqa: E731
    names = [r[0] for r in q("SELECT last_name FROM members WHERE member_number LIKE 'DRILL-%' ORDER BY member_number")]
    statuses = tuple(r[0] for r in q("SELECT ms.status FROM memberships ms JOIN members m ON m.member_id = ms.member_id "
                                     "WHERE m.member_number LIKE 'DRILL-%' ORDER BY m.member_number"))
    paid = q("SELECT ROUND(COALESCE(SUM(amount_paid), 0), 2) FROM payments WHERE payment_number LIKE 'DRILL-PAY-%'")[0][0]
    minutes = tuple(r[0] for r in q("SELECT a.duration_minutes FROM attendance a JOIN members m ON m.member_id = a.member_id "
                                    "WHERE m.member_number LIKE 'DRILL-%' ORDER BY a.attendance_id"))
    expiring = q("SELECT COUNT(*) FROM expiration_records e JOIN memberships ms ON ms.membership_id = e.membership_id "
                 "JOIN members m ON m.member_id = ms.member_id WHERE m.member_number LIKE 'DRILL-%'")[0][0]
    return {
        "members": (names == ["Alpha", "Bravo", "Charlie"], "Alpha, Bravo, Charlie found" if names else "sample members missing"),
        "memberships": (statuses == expected["statuses"], "statuses " + "/".join(statuses) if statuses else "none found"),
        "payments": (paid == expected["paid_total"], f"sample payments total {paid:,.2f}"),
        "attendance": (minutes == expected["minutes"], "visits of " + " and ".join(str(m) for m in minutes) + " minutes" if minutes else "none found"),
        "expiration_records": (expiring == 3, f"{expiring} expiration records"),
    }


def run_drill():
    """Runs the 12 lab activities on a temporary copy of the live database.
    Returns {'ok', 'steps': [{'n', 'activity', 'ok', 'detail'}], 'seconds'}.
    (The backup is taken after the sample data exists, otherwise there would be nothing to recover.)"""
    started = time.perf_counter()
    steps = []

    def add(n, activity, ok, detail):
        steps.append({"n": n, "activity": activity, "ok": bool(ok), "detail": detail})

    work = tempfile.mkdtemp(prefix="gym_drill_")
    try:
        scratch = os.path.join(work, "scratch.db")
        _copy_db(config.DATABASE, scratch)               # a copy: the live database is only read
        conn = sqlite3.connect(scratch)
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            expected = _add_sample_data(conn)
            add(2, "Record sample members", True, "3 sample members added (DRILL-001 to DRILL-003)")
            add(3, "Create memberships", True, "3 memberships added with expiration records")
            add(5, "Record payments", True, "2 payments added (1 paid, 1 partial); the pending membership is unpaid")
            add(4, "Record attendance", True, "2 completed visits added")
            before = {t: _fingerprint(conn, t) for t in CORE_TABLES}
            conn.close()

            backup = create_backup(source=scratch, dest_dir=work)
            info = check_database(os.path.join(work, backup))
            add(1, "Create a complete database backup", info["ok"],
                f"{backup} saved and checked: " + ", ".join(f"{v} {k.replace('_', ' ')}" for k, v in info["counts"].items()))

            conn = sqlite3.connect(scratch)
            conn.execute("PRAGMA foreign_keys = ON")
            for table in ("notifications", "attendance", "payments", "expiration_records", "memberships", "members"):
                conn.execute(f"DELETE FROM {table}")
            conn.commit()
            left = table_counts(conn)
            conn.close()
            add(6, "Simulate data loss", all(v == 0 for v in left.values()),
                "all members, memberships, payments, attendance and expiration records deleted (" +
                ", ".join(f"{k.replace('_', ' ')} {v}" for k, v in left.items()) + ")")

            _copy_db(os.path.join(work, backup), scratch)
            conn = sqlite3.connect(scratch)
            conn.execute("PRAGMA foreign_keys = ON")
            add(7, "Restore the database", check_database(scratch)["ok"], "backup copied back; integrity check passed")

            checks = _sample_checks(conn, expected)
            for n, (table, label) in zip(range(8, 13), (("members", "Verify members"), ("memberships", "Verify memberships"),
                                                         ("payments", "Verify payments"), ("attendance", "Verify attendance"),
                                                         ("expiration_records", "Verify expiration records"))):
                now = _fingerprint(conn, table)
                same = now == before[table]
                sample_ok, sample_text = checks[table]
                add(n, label, same and sample_ok,
                    f"{now[0]} rows, identical to before the loss (checksum {now[1]}); {sample_text}" if same and sample_ok
                    else f"MISMATCH: {before[table][0]} rows before, {now[0]} after; {sample_text}")
            conn.close()
        finally:
            try:
                conn.close()
            except Exception:
                pass
    except (BackupError, sqlite3.Error) as e:
        add(0, "Recovery drill stopped", False, str(e))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    steps.sort(key=lambda s: s["n"])
    return {"ok": bool(steps) and all(s["ok"] for s in steps) and len(steps) == 12,
            "steps": steps, "seconds": time.perf_counter() - started}
