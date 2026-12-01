"""Lab 44: Database Backup and Recovery - tests.

Run from the project folder:            python -m unittest tests.test_backup -v
Make the Backup and Recovery report:    python -m tests.report backup
"""
import os
import random
import shutil
import sqlite3
import unittest

import config
import tests                                   # noqa: F401  (switches the app to a temporary database)
from app import app
tests.quiet(app)
from database.db import get_db                 # noqa: E402
from models import backup_model                # noqa: E402
from models.backup_model import BackupError    # noqa: E402


def login(username, password="password123"):
    client = app.test_client()
    client.post("/login", data={"username": username, "password": password})
    return client


def q(sql, *params):
    db = get_db()
    try:
        return db.execute(sql, params).fetchall()
    finally:
        db.close()


def run(sql, *params):
    db = get_db()
    try:
        cur = db.execute(sql, params)
        db.commit()
        return cur.lastrowid
    finally:
        db.close()


def add_member(tag):
    return run("INSERT INTO members (member_number,first_name,last_name,gender,date_of_birth,contact_number,email) "
               "VALUES (?,?,?,?,?,?,?)", f"BK-{tag}", "Backup", tag, "Male", "1999-01-01",
               f"0{random.randint(10**9, 10**10 - 1)}", f"{tag.lower()}@backup.example")


def member_count():
    return q("SELECT COUNT(*) c FROM members")[0]["c"]


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.saved = tests.snapshot()
        cls.admin = login("admin", "admin123")

    @classmethod
    def tearDownClass(cls):
        tests.restore(cls.saved)
        shutil.rmtree(config.BACKUP_DIR, ignore_errors=True)

    def setUp(self):
        shutil.rmtree(config.BACKUP_DIR, ignore_errors=True)


# ------------------------------------------------------------------------------------------------
class TestBackup(Base):
    """Backup: a complete, checked copy of the database"""

    def test_backup_is_a_complete_valid_copy(self):
        """The backup file passes the check and holds the same number of rows as the live database"""
        add_member("A1")
        name = backup_model.create_backup()
        self.assertRegex(name, r"^gym_backup_\d{8}_\d{6}\.db$")
        check = backup_model.check_database(backup_model.resolve(name))
        self.assertTrue(check["ok"], check["problems"])
        self.assertEqual(check["counts"], backup_model.current_counts())

    def test_backup_is_a_separate_file(self):
        """Changing the live database afterwards does not change the backup"""
        name = backup_model.create_backup()
        before = backup_model.check_database(backup_model.resolve(name))["counts"]["members"]
        add_member("A2")
        self.assertEqual(backup_model.check_database(backup_model.resolve(name))["counts"]["members"], before)
        self.assertEqual(member_count(), before + 1)

    def test_two_backups_in_the_same_second_get_different_names(self):
        """Creating backups quickly never overwrites an earlier one"""
        names = {backup_model.create_backup() for _ in range(3)}
        self.assertEqual(len(names), 3)

    def test_list_shows_newest_first_with_counts(self):
        """The list shows each backup with its row counts"""
        first = backup_model.create_backup()
        second = backup_model.create_backup()
        listed = backup_model.list_backups()
        self.assertEqual([b["name"] for b in listed], [second, first])
        self.assertTrue(all(b["ok"] and b["counts"]["members"] is not None for b in listed))


# ------------------------------------------------------------------------------------------------
class TestRecovery(Base):
    """Recovery: data loss, restore and verification"""

    def test_deleted_data_comes_back_after_restore(self):
        """Delete members, restore the backup: every member is back and rows are identical"""
        add_member("R1")
        add_member("R2")
        before = {t: backup_model._fingerprint(sqlite3.connect(config.DATABASE), t) for t in backup_model.CORE_TABLES}
        name = backup_model.create_backup()
        db = get_db()
        for table in ("notifications", "attendance", "payments", "expiration_records", "memberships", "members"):
            db.execute(f"DELETE FROM {table}")
        db.commit()
        db.close()
        self.assertEqual(member_count(), 0)                                 # the data loss really happened
        result = backup_model.restore_backup(name)
        self.assertGreater(member_count(), 0)
        after = {t: backup_model._fingerprint(sqlite3.connect(config.DATABASE), t) for t in backup_model.CORE_TABLES}
        self.assertEqual(after, before)
        self.assertEqual(result["counts"], backup_model.current_counts())

    def test_restore_saves_the_current_data_first(self):
        """A 'before restore' backup holds the data that the restore replaced"""
        name = backup_model.create_backup()
        extra = add_member("R3")
        result = backup_model.restore_backup(name)
        self.assertRegex(result["safety"], r"^gym_prerestore_")
        self.assertEqual(q("SELECT COUNT(*) c FROM members WHERE member_id = ?", extra)[0]["c"], 0)
        safety = sqlite3.connect(backup_model.resolve(result["safety"]))
        self.assertEqual(safety.execute("SELECT COUNT(*) FROM members WHERE member_id = ?", (extra,)).fetchone()[0], 1)
        safety.close()
        backup_model.restore_backup(result["safety"])                       # and the restore can be undone
        self.assertEqual(q("SELECT COUNT(*) c FROM members WHERE member_id = ?", extra)[0]["c"], 1)

    def test_damaged_backup_is_refused_and_data_is_kept(self):
        """A corrupt file is shown as Damaged and cannot be restored; live data is untouched"""
        bad = os.path.join(backup_model.backup_dir(), "gym_backup_20200101_000000.db")
        with open(bad, "wb") as f:
            f.write(b"this is not a database" * 50)
        self.assertFalse(backup_model.list_backups()[0]["ok"])
        before = member_count()
        with self.assertRaises(BackupError):
            backup_model.restore_backup("gym_backup_20200101_000000.db")
        self.assertEqual(member_count(), before)

    def test_database_without_gym_tables_is_refused(self):
        """A healthy SQLite file that is not a gym database cannot be restored"""
        other = os.path.join(backup_model.backup_dir(), "gym_backup_20200101_000001.db")
        conn = sqlite3.connect(other)
        conn.execute("CREATE TABLE notes (id INTEGER)")
        conn.commit()
        conn.close()
        with self.assertRaises(BackupError) as cm:
            backup_model.restore_backup("gym_backup_20200101_000001.db")
        self.assertIn("Missing tables", str(cm.exception))

    def test_only_backup_file_names_are_accepted(self):
        """Folders, '..' and other file names are rejected"""
        for bad in ("../test_gym.db", "..\\x.db", "gym.db", "gym_backup_1.db", "/etc/passwd", "gym_backup_20200101_000000.db/../x"):
            with self.assertRaises(BackupError, msg=bad):
                backup_model.resolve(bad)

    def test_users_and_plans_survive_a_restore(self):
        """Logins and plans come back too (the whole database is restored)"""
        name = backup_model.create_backup()
        run("DELETE FROM payments")
        run("DELETE FROM attendance")
        backup_model.restore_backup(name)
        self.assertGreaterEqual(q("SELECT COUNT(*) c FROM users")[0]["c"], 6)
        self.assertGreaterEqual(q("SELECT COUNT(*) c FROM membership_plans")[0]["c"], 4)
        self.assertEqual(q("SELECT COUNT(*) c FROM bugs")[0]["c"] >= 9, True)


# ------------------------------------------------------------------------------------------------
class TestRecoveryDrill(Base):
    """Recovery drill: the 12 lab activities on a temporary copy"""

    def test_all_twelve_activities_pass(self):
        """Every activity of Lab 44 passes and each verify step compares real checksums"""
        result = backup_model.run_drill()
        self.assertTrue(result["ok"], [s for s in result["steps"] if not s["ok"]])
        self.assertEqual([s["n"] for s in result["steps"]], list(range(1, 13)))
        verify = [s for s in result["steps"] if s["activity"].startswith("Verify")]
        self.assertEqual(len(verify), 5)
        self.assertTrue(all("checksum" in s["detail"] for s in verify))

    def test_drill_leaves_the_real_database_unchanged(self):
        """The drill never writes to the live database"""
        before = {t: backup_model._fingerprint(sqlite3.connect(config.DATABASE), t) for t in backup_model.CORE_TABLES}
        backup_model.run_drill()
        after = {t: backup_model._fingerprint(sqlite3.connect(config.DATABASE), t) for t in backup_model.CORE_TABLES}
        self.assertEqual(after, before)
        self.assertEqual(q("SELECT COUNT(*) c FROM members WHERE member_number LIKE 'DRILL-%'")[0]["c"], 0)
        self.assertEqual(backup_model.list_backups(), [])                    # and keeps no files

    def test_drill_detects_a_restore_that_loses_data(self):
        """If the restore step did not bring the data back, verification reports a mismatch"""
        real_copy = backup_model._copy_db
        calls = []

        def bad_copy(source, dest):
            calls.append(dest)
            real_copy(source, dest)
            if len(calls) == 3:                                              # the restore step: drop a member afterwards
                conn = sqlite3.connect(dest)
                conn.execute("PRAGMA foreign_keys = OFF")
                conn.execute("DELETE FROM members WHERE member_number = 'DRILL-002'")
                conn.commit()
                conn.close()
        backup_model._copy_db = bad_copy
        try:
            result = backup_model.run_drill()
        finally:
            backup_model._copy_db = real_copy
        self.assertFalse(result["ok"])
        self.assertTrue(any("MISMATCH" in s["detail"] for s in result["steps"]))


# ------------------------------------------------------------------------------------------------
class TestBackupPages(Base):
    """Backup & Recovery pages: Administrator only, with a typed confirmation to restore"""

    def test_only_the_administrator_can_open_the_pages(self):
        """Administrator 200; Gym Manager, Receptionist, Cashier, Trainer, Report Officer 403"""
        self.assertEqual(self.admin.get("/backup/").status_code, 200)
        for user in ("manager", "reception", "cashier", "trainer", "reports"):
            client = login(user)
            self.assertEqual(client.get("/backup/").status_code, 403, user)
            self.assertEqual(client.post("/backup/create").status_code, 403, user)
            self.assertEqual(client.post("/backup/drill").status_code, 403, user)
        self.assertIn(b"Backup &amp; Recovery", self.admin.get("/members/").data)
        self.assertNotIn(b"Backup &amp; Recovery", login("manager").get("/members/").data)

    def test_create_backup_from_the_page(self):
        """The button creates a file and the list shows it"""
        response = self.admin.post("/backup/create", follow_redirects=True)
        self.assertIn(b"Backup saved", response.data)
        self.assertEqual(len(backup_model.list_backups()), 1)
        self.assertIn(backup_model.list_backups()[0]["name"].encode(), response.data)

    def test_download_gives_a_sqlite_file(self):
        """Download returns the real database file"""
        name = backup_model.create_backup()
        response = self.admin.get(f"/backup/{name}/download")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data.startswith(b"SQLite format 3\x00"))
        self.assertIn("attachment", response.headers["Content-Disposition"])

    def test_restore_needs_the_typed_word(self):
        """Restore does nothing without RESTORE, and works with it"""
        name = backup_model.create_backup()
        extra = add_member("P1")
        page = f"/backup/{name}/restore"
        self.assertIn(b"Type", self.admin.get(page).data)
        refused = self.admin.post(page, data={"confirm": "yes"})
        self.assertIn(b"to confirm", refused.data)
        self.assertEqual(q("SELECT COUNT(*) c FROM members WHERE member_id = ?", extra)[0]["c"], 1)
        done = self.admin.post(page, data={"confirm": "RESTORE"}, follow_redirects=True)
        self.assertIn(b"Database restored", done.data)
        self.assertEqual(q("SELECT COUNT(*) c FROM members WHERE member_id = ?", extra)[0]["c"], 0)

    def test_unknown_file_names_are_handled(self):
        """A made-up name redirects with a message instead of an error page"""
        for url in ("/backup/nothing.db/download", "/backup/nothing.db/restore",
                    "/backup/gym_backup_20200101_000000.db/restore"):
            self.assertEqual(self.admin.get(url).status_code, 302, url)

    def test_drill_page_shows_the_twelve_steps(self):
        """Run Recovery Drill shows 12 PASS rows"""
        page = self.admin.post("/backup/drill").data.decode()
        self.assertIn("all 12 activities succeeded", page)
        self.assertEqual(page.count(">PASS<"), 12)
        self.assertNotIn(">FAIL<", page)


if __name__ == "__main__":
    unittest.main()
