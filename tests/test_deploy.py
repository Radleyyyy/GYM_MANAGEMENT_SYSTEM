"""Lab 45: Deployment, Documentation and Final Demonstration - tests.

Run from the project folder:            python -m unittest tests.test_deploy -v
Make the Deployment Test Report:        python -m tests.report deploy
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import config
import tests                                   # noqa: F401  (switches the app to a temporary database)
from app import app
tests.quiet(app)
from database.db import get_db                 # noqa: E402
from models import user_model                  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STRONG = "Str0ng-Pass-2026"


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


class Isolated(unittest.TestCase):
    """Tests that change accounts or data restore the database afterwards."""

    @classmethod
    def setUpClass(cls):
        cls.saved = tests.snapshot()
        cls.admin = login("admin", "admin123")

    @classmethod
    def tearDownClass(cls):
        tests.restore(cls.saved)
        user_model._failures.clear()


# ------------------------------------------------------------------------------------------------
class TestUserManagement(Isolated):
    """User accounts: add, edit, reset passwords, change your own password"""

    def new_user(self, username, role="Receptionist", password=STRONG, **extra):
        data = {"username": username, "full_name": f"Test {username}", "role": role, "password": password, "confirm": password}
        data.update(extra)
        return self.admin.post("/users/new", data=data, follow_redirects=True)

    def test_only_the_administrator_manages_users(self):
        """Administrator 200; every other role gets 403 on the user pages"""
        self.assertEqual(self.admin.get("/users/").status_code, 200)
        for user in ("manager", "reception", "cashier", "trainer", "reports"):
            client = login(user)
            for method, url in (("get", "/users/"), ("get", "/users/new"), ("post", "/users/new"), ("get", "/users/1/edit"), ("post", "/users/1/password")):
                self.assertEqual(getattr(client, method)(url).status_code, 403, f"{user} {method} {url}")

    def test_list_never_shows_password_hashes(self):
        """The user list shows accounts but no password data"""
        page = self.admin.get("/users/").data.decode()
        self.assertIn("reception", page)
        self.assertNotIn("pbkdf2", page)
        self.assertNotIn("scrypt", page)

    def test_new_user_can_log_in_and_gets_only_their_role(self):
        """A new Cashier logs in, opens payments, and is refused the member list"""
        self.assertIn(b"created", self.new_user("newcashier", "Cashier").data)
        client = login("newcashier", STRONG)
        self.assertEqual(client.get("/payments/").status_code, 200)
        self.assertEqual(client.get("/members/").status_code, 403)
        self.assertNotEqual(q("SELECT password_hash FROM users WHERE username='newcashier'")[0][0], STRONG)

    def test_new_user_validation(self):
        """Weak or mismatched passwords, bad usernames, bad roles and duplicate usernames are refused"""
        before = len(q("SELECT 1 FROM users"))
        cases = (self.new_user("weakpw1", password="short1"),                       # too short
                 self.new_user("weakpw2", password="password123"),                   # known weak
                 self.new_user("weakpw3", password="onlyletters"),                   # no digit
                 self.new_user("weakpw4", password=STRONG, confirm="Different-1234"),  # mismatch
                 self.new_user("a b", password=STRONG),                              # bad username
                 self.new_user("badrole", role="Superuser"),
                 self.new_user("Reception"))                                         # duplicate, any capitals
        for r in cases:
            self.assertIn(b"flash-error", r.data)
        self.assertEqual(len(q("SELECT 1 FROM users")), before)

    def test_edit_role_and_deactivate(self):
        """Changing a role changes access; an inactive account cannot log in"""
        self.new_user("shifter", "Cashier")
        uid = q("SELECT user_id FROM users WHERE username='shifter'")[0][0]
        self.admin.post(f"/users/{uid}/edit", data={"full_name": "Shift Person", "role": "Trainer", "status": "active"})
        self.assertEqual(login("shifter", STRONG).get("/payments/").status_code, 403)
        self.admin.post(f"/users/{uid}/edit", data={"full_name": "Shift Person", "role": "Trainer", "status": "inactive"})
        self.assertNotIn(b"Log Out", login("shifter", STRONG).get("/attendance/", follow_redirects=True).data)

    def test_the_last_administrator_is_protected(self):
        """You cannot deactivate yourself, or demote or deactivate the last active Administrator"""
        admin_id = q("SELECT user_id FROM users WHERE username='admin'")[0][0]
        for data in ({"full_name": "x", "role": "Administrator", "status": "inactive"},
                     {"full_name": "x", "role": "Cashier", "status": "active"}):
            response = self.admin.post(f"/users/{admin_id}/edit", data=data)
            self.assertIn(b"flash-error", response.data)
        row = q("SELECT role, status FROM users WHERE user_id=?", admin_id)[0]
        self.assertEqual((row["role"], row["status"]), ("Administrator", "active"))
        # with a second administrator the first may be demoted, but a lone admin still may not deactivate itself
        self.new_user("admin2", "Administrator")
        second = login("admin2", STRONG)
        mine = q("SELECT user_id FROM users WHERE username='admin2'")[0][0]
        self.assertIn(b"cannot deactivate your own", second.post(f"/users/{mine}/edit", data={"full_name": "x", "role": "Administrator", "status": "inactive"}).data)
        self.assertIsNone(user_model.update_user(admin_id, "System Administrator", "Gym Manager", "active", mine))
        user_model.update_user(admin_id, "System Administrator", "Administrator", "active", mine)

    def test_reset_password(self):
        """The old password stops working, the new one works, and a lock-out is cleared"""
        self.new_user("forgetful", "Receptionist")
        for _ in range(user_model.MAX_ATTEMPTS):
            login("forgetful", "wrong-password")
        self.assertIn(b"Too many", app.test_client().post("/login", data={"username": "forgetful", "password": STRONG}).data)
        uid = q("SELECT user_id FROM users WHERE username='forgetful'")[0][0]
        self.assertIn(b"changed", self.admin.post(f"/users/{uid}/password", data={"password": "New-Pass-5678", "confirm": "New-Pass-5678"}, follow_redirects=True).data)
        self.assertEqual(login("forgetful", STRONG).get("/members/").status_code, 302)       # old password: not logged in
        self.assertEqual(login("forgetful", "New-Pass-5678").get("/members/").status_code, 200)
        self.assertIn(b"flash-error", self.admin.post(f"/users/{uid}/password", data={"password": "short", "confirm": "short"}).data)

    def test_change_own_password(self):
        """Every role can open the page; wrong current, same, weak and mismatched passwords are refused; a good change works"""
        for user in ("admin", "manager", "reception", "cashier", "trainer", "reports"):
            client = login(user, "admin123" if user == "admin" else "password123")
            self.assertEqual(client.get("/account/password").status_code, 200, user)
        self.new_user("selfchange", "Trainer")
        c = login("selfchange", STRONG)
        for data in ({"current": "wrong-one-1", "password": "Another-Pass-9", "confirm": "Another-Pass-9"},
                     {"current": STRONG, "password": STRONG, "confirm": STRONG},
                     {"current": STRONG, "password": "weak", "confirm": "weak"},
                     {"current": STRONG, "password": "Another-Pass-9", "confirm": "Mismatch-Pass-9"}):
            self.assertIn(b"flash-error", c.post("/account/password", data=data).data)
        done = c.post("/account/password", data={"current": STRONG, "password": "Another-Pass-9", "confirm": "Another-Pass-9"}, follow_redirects=True)
        self.assertIn(b"password was changed", done.data)
        self.assertEqual(login("selfchange", "Another-Pass-9").get("/attendance/").status_code, 200)
        self.assertEqual(login("selfchange", STRONG).get("/attendance/").status_code, 302)

    def test_password_rules(self):
        """password_problem accepts a good password and explains each bad one"""
        self.assertIsNone(user_model.password_problem(STRONG, "someone"))
        for bad in ("short1", "admin123", "password123", "12345678901", "abcdefghijk", "someone99"):
            self.assertIsNotNone(user_model.password_problem(bad, "someone99"), bad)


# ------------------------------------------------------------------------------------------------
class TestHealthCheck(unittest.TestCase):
    """Health check: the hosting service can see that the system and database work"""

    def test_health_is_public_and_shows_only_the_status(self):
        """/health answers without a login and reveals nothing else"""
        response = app.test_client().get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(json.loads(response.data), {"status": "ok", "database": "ok"})

    def test_health_reports_a_broken_database(self):
        """If the database cannot be opened, /health answers 503, not 200"""
        with mock.patch("database.db.get_db", side_effect=RuntimeError("boom")):
            response = app.test_client().get("/health")
        self.assertEqual(response.status_code, 503)
        self.assertNotIn(b"boom", response.data)


# ------------------------------------------------------------------------------------------------
class TestProductionMode(unittest.TestCase):
    """Production mode: unsafe settings stop the system from starting; safe ones give a clean, locked-down system"""

    def start(self, **env):
        """Start the app in a fresh interpreter with a fresh database and report what it did."""
        tmp = tempfile.mkdtemp(prefix="gym_prod_")
        base = {k: v for k, v in os.environ.items() if k not in ("GYM_ENV", "SECRET_KEY", "ADMIN_PASSWORD", "DATABASE_PATH", "BACKUP_DIR", "LOG_DIR")}
        base.update(DATABASE_PATH=os.path.join(tmp, "gym.db"), BACKUP_DIR=os.path.join(tmp, "b"), LOG_DIR=os.path.join(tmp, "l"))
        base.update(env)
        code = ("import json, sqlite3, config\n"
                "from app import app\n"
                "c = sqlite3.connect(config.DATABASE)\n"
                "out = {'users': [r[0] for r in c.execute('SELECT username FROM users')],\n"
                "       'members': c.execute('SELECT COUNT(*) FROM members').fetchone()[0],\n"
                "       'plans': c.execute('SELECT COUNT(*) FROM membership_plans').fetchone()[0],\n"
                "       'secure': app.config['SESSION_COOKIE_SECURE'], 'debug': app.debug}\n"
                "t = app.test_client()\n"
                f"r = t.post('/login', data={{'username': 'admin', 'password': {STRONG!r}}}, base_url='https://localhost')\n"
                "out['login'] = r.status_code\n"
                "out['cookie'] = r.headers.get('Set-Cookie', '')\n"
                "out['old_default'] = app.test_client().post('/login', data={'username': 'admin', 'password': 'admin123'}, base_url='https://localhost').status_code\n"
                "print('RESULT' + json.dumps(out))\n")
        done = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env=base, capture_output=True, text=True, timeout=120)
        match = re.search(r"RESULT(\{.*\})", done.stdout)
        return done, (json.loads(match.group(1)) if match else None)

    def test_refuses_to_start_without_a_secret_key(self):
        """GYM_ENV=production without SECRET_KEY: the system stops with a clear message"""
        done, out = self.start(GYM_ENV="production", ADMIN_PASSWORD=STRONG)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("SECRET_KEY", done.stderr)

    def test_refuses_the_default_or_short_secret_key(self):
        """The default 'change-this-later' and short keys are refused"""
        for key in ("change-this-later", "tooshort"):
            done, out = self.start(GYM_ENV="production", SECRET_KEY=key, ADMIN_PASSWORD=STRONG)
            self.assertNotEqual(done.returncode, 0, key)

    def test_refuses_to_create_the_first_admin_without_a_good_password(self):
        """A new production database needs ADMIN_PASSWORD, and it may not be a weak one"""
        for pw in (None, "admin123", "short1"):
            env = dict(GYM_ENV="production", SECRET_KEY="k" * 40)
            if pw:
                env["ADMIN_PASSWORD"] = pw
            done, out = self.start(**env)
            self.assertNotEqual(done.returncode, 0, pw)
            self.assertIn("ADMIN_PASSWORD", done.stderr)

    def test_clean_locked_down_production_start(self):
        """Good settings: only the admin account, no demo members, plans kept, secure cookie, no debug, default password rejected"""
        done, out = self.start(GYM_ENV="production", SECRET_KEY="k" * 40, ADMIN_PASSWORD=STRONG)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(out["users"], ["admin"])
        self.assertEqual(out["members"], 0)
        self.assertGreaterEqual(out["plans"], 4)
        self.assertTrue(out["secure"])
        self.assertFalse(out["debug"])
        self.assertEqual(out["login"], 302)                                    # the production password works
        self.assertEqual(out["old_default"], 200)                              # admin123 is refused (login page again)
        self.assertIn("Secure", out["cookie"])
        self.assertIn("HttpOnly", out["cookie"])
        self.assertIn("SameSite=Lax", out["cookie"])

    def test_development_start_keeps_the_demo_data(self):
        """Without GYM_ENV the system behaves as before: demo accounts and demo members exist"""
        done, out = self.start()
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(len(out["users"]), 6)
        self.assertEqual(out["members"], 3)
        self.assertFalse(out["secure"])

    def test_deployment_check_passes_in_production(self):
        """deploy_check.py reports no failure for a correct production setup"""
        tmp = tempfile.mkdtemp(prefix="gym_chk_")
        env = {k: v for k, v in os.environ.items() if k not in ("GYM_ENV", "SECRET_KEY", "ADMIN_PASSWORD")}
        env.update(GYM_ENV="production", SECRET_KEY="k" * 40, ADMIN_PASSWORD=STRONG, DATABASE_PATH=os.path.join(tmp, "gym.db"),
                   BACKUP_DIR=os.path.join(tmp, "b"), LOG_DIR=os.path.join(tmp, "l"))
        done = subprocess.run([sys.executable, "deploy_check.py"], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertNotIn("  FAIL", done.stdout)

    def test_deployment_check_fails_on_unsafe_production(self):
        """deploy_check.py reports FAIL when a development database (demo accounts) is used in production mode"""
        tmp = tempfile.mkdtemp(prefix="gym_chk_")
        env = {k: v for k, v in os.environ.items() if k not in ("GYM_ENV", "SECRET_KEY", "ADMIN_PASSWORD")}
        env.update(DATABASE_PATH=os.path.join(tmp, "gym.db"), BACKUP_DIR=os.path.join(tmp, "b"), LOG_DIR=os.path.join(tmp, "l"))
        subprocess.run([sys.executable, "-c", "import app"], cwd=ROOT, env=env, capture_output=True, timeout=120)     # makes a development database
        env.update(GYM_ENV="production", SECRET_KEY="k" * 40)
        done = subprocess.run([sys.executable, "deploy_check.py"], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
        self.assertEqual(done.returncode, 1, done.stdout)
        self.assertIn("FAIL  No account still uses a default password", done.stdout)
        self.assertIn("FAIL  Demo accounts removed", done.stdout)
        self.assertIn("FAIL  No leftover demo or test members", done.stdout)


# ------------------------------------------------------------------------------------------------
class TestDeploymentTest(Isolated):
    """The deployment test (smoke_test.py) that you run against the deployed system"""

    def run_smoke(self, full):
        import smoke_test
        client = smoke_test.LocalClient(app)
        return smoke_test.Smoke(client, "admin", "admin123", full, smoke_test.make_renewable(app) if full else None).run()

    def test_full_test_passes_all_checks(self):
        """Login, member, plan, membership, payment, attendance, expiration, renewal, reports, dashboard and logout all pass"""
        outcome = self.run_smoke(full=True)
        self.assertTrue(outcome["ok"], [r for r in outcome["results"] if not r["ok"]])
        self.assertEqual([r["n"] for r in outcome["results"]], list(range(13)))

    def test_read_only_test_creates_no_data(self):
        """Without --full nothing is written: member, plan and payment counts stay the same"""
        before = [q(f"SELECT COUNT(*) FROM {t}")[0][0] for t in ("members", "membership_plans", "memberships", "payments", "attendance")]
        outcome = self.run_smoke(full=False)
        after = [q(f"SELECT COUNT(*) FROM {t}")[0][0] for t in ("members", "membership_plans", "memberships", "payments", "attendance")]
        self.assertTrue(outcome["ok"], [r for r in outcome["results"] if not r["ok"]])
        self.assertEqual(before, after)

    def test_a_broken_page_is_caught(self):
        """If a main page fails, the test reports FAIL instead of passing"""
        import smoke_test
        client = smoke_test.LocalClient(app)
        real = client.request

        def broken(method, path, data=None, follow=False):
            if path == "/reports/revenue":
                return smoke_test.Reply(500, None, "error", {})
            return real(method, path, data, follow)
        client.request = broken
        outcome = smoke_test.Smoke(client, "admin", "admin123", False).run()
        self.assertFalse(outcome["ok"])
        self.assertTrue(any("/reports/revenue" in r["detail"] for r in outcome["results"] if not r["ok"]))

    def test_wrong_password_is_reported(self):
        """A wrong password makes the login check fail and stops the test"""
        import smoke_test
        outcome = smoke_test.Smoke(smoke_test.LocalClient(app), "admin", "not-the-password", False).run()
        self.assertFalse(outcome["ok"])
        self.assertEqual([r["n"] for r in outcome["results"] if not r["ok"]], [1])


# ------------------------------------------------------------------------------------------------
class TestDeploymentDocuments(unittest.TestCase):
    """Deliverables: every part of Lab 45 has its document, with the sections the lab sheet asks for"""

    def read(self, rel):
        path = os.path.join(ROOT, rel)
        self.assertTrue(os.path.exists(path), f"{rel} is missing")
        return open(path, encoding="utf-8").read()

    def test_requirements_list_the_libraries(self):
        """requirements.txt names Flask and gunicorn"""
        text = self.read("requirements.txt").lower()
        self.assertIn("flask", text)
        self.assertIn("gunicorn", text)

    def test_deployment_checklist_covers_part_a(self):
        """Production database, configuration, accounts, security, backup, libraries, assets and the checklist itself"""
        text = self.read("docs/Deployment_Checklist.md")
        for item in ("Production database", "Application configuration", "User accounts", "Security settings",
                     "Database backup", "Required libraries", "Application assets", "Deployment checklist"):
            self.assertIn(item, text, item)

    def test_deployment_test_report_covers_part_b(self):
        """The ten deployment tests are all in the report"""
        text = self.read("docs/Deployment_Test_Report.md")
        for item in ("Login", "Member registration", "Plan registration", "Membership registration", "Payment",
                     "Attendance", "Expiration", "Renewal", "Reports", "Dashboard"):
            self.assertIn(item, text, item)

    def test_user_manual_has_the_fourteen_sections_in_order(self):
        """User Manual sections 1-14 of Part C, in order"""
        text = self.read("docs/User_Manual.md")
        titles = ("System Introduction", "Login", "Dashboard", "Member Management", "Membership Plans", "Membership Registration",
                  "Attendance", "Payment", "Expiration Monitoring", "Membership Renewal", "Reports", "User Management", "Logout", "Troubleshooting")
        position = 0
        for n, title in enumerate(titles, start=1):
            m = re.search(rf"^## {n}\. {re.escape(title)}\s*$", text[position:], re.M)
            self.assertIsNotNone(m, f"section {n}. {title}")
            position += m.end()

    def test_demonstration_guide_follows_the_flow(self):
        """The 15 steps of the final demonstration, in order"""
        text = self.read("docs/Final_Demonstration_Guide.md")
        steps = ("LOGIN", "REGISTER MEMBER", "CREATE MEMBERSHIP PLAN", "ASSIGN MEMBERSHIP", "CALCULATE FEE", "PROCESS PAYMENT",
                 "ACTIVATE MEMBERSHIP", "MEMBER CHECK-IN", "MEMBER CHECK-OUT", "VIEW ATTENDANCE", "MONITOR EXPIRATION",
                 "RENEW MEMBERSHIP", "GENERATE REPORTS", "VIEW DASHBOARD", "LOGOUT")
        position = 0
        for n, step in enumerate(steps, start=1):
            m = re.search(rf"^### {n}\. {re.escape(step)}\s*$", text[position:], re.M)
            self.assertIsNotNone(m, f"step {n}. {step}")
            position += m.end()

    def test_readme_explains_setup_and_deployment(self):
        """README has setup, run, test and deploy instructions"""
        text = self.read("README.md")
        for item in ("pip install -r requirements.txt", "python app.py", "GYM_ENV=production", "gunicorn app:app", "deploy_check.py", "smoke_test.py"):
            self.assertIn(item, text, item)


if __name__ == "__main__":
    unittest.main()
