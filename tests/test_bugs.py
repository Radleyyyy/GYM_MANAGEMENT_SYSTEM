"""Lab 43: Bug Tracking and System Refinement - retest of every fixed bug, plus the bug tracker itself.

Each fix has a test that fails on the old code and passes on the new code (the "Retest" activity).

Run from the project folder:             python -m unittest tests.test_bugs -v
Make the Bug Fix Retest Report:          python -m tests.report bugs
"""
import os
import random
import time
import unittest
from datetime import date, datetime, timedelta
from unittest import mock

import tests                                   # noqa: F401  (switches the app to a temporary database)
from app import app
tests.quiet(app)
from database.db import get_db                 # noqa: E402
from models import (attendance_model, bug_model, dashboard_model, member_model, membership_model,   # noqa: E402
                    notification_model, payment_model, renewal_model, report_model)

TODAY = date.today()
NOW = datetime.now().replace(microsecond=0)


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


def make_member(tag):
    return run("INSERT INTO members (member_number,first_name,last_name,gender,date_of_birth,contact_number,email) "
               "VALUES (?,?,?,?,?,?,?)", f"B43-{tag}", "Bug", tag, "Male", "1999-01-01",
               f"0{random.randint(10**9, 10**10 - 1)}", f"{tag.lower()}@bug43.example")


def make_membership(member_id, status="active", start=None, end=None, fee=1000):
    start = start or TODAY - timedelta(days=5)
    end = end or TODAY + timedelta(days=25)
    ms = run("INSERT INTO memberships (member_id,plan_id,start_date,end_date,membership_fee,status) VALUES (?,?,?,?,?,?)",
             member_id, 1, start.isoformat(), end.isoformat(), fee, status)
    run("INSERT INTO expiration_records (membership_id, expiration_date, expiry_status) VALUES (?,?,'active')",
        ms, end.isoformat())
    return ms


def open_visit(member_id, membership_id, hours_ago):
    when = (NOW - timedelta(hours=hours_ago)).strftime("%Y-%m-%d %H:%M:%S")
    return run("INSERT INTO attendance (member_id, membership_id, check_in_time) VALUES (?,?,?)",
               member_id, membership_id, when)


def notices(member_id):
    return q("SELECT notification_type, is_read FROM notifications WHERE member_id = ?", member_id)


# ------------------------------------------------------------------------------------------------
class TestB005ManualActivation(unittest.TestCase):
    """B005 Memberships (Critical): an unpaid pending membership cannot be activated by hand"""

    @classmethod
    def setUpClass(cls):
        cls.admin = login("admin", "admin123")

    def test_activate_button_is_refused_and_member_stays_out(self):
        """Posting 'active' for an unpaid pending membership changes nothing and check-in stays denied"""
        member = make_member("B005A")
        ms = make_membership(member, "pending", start=TODAY, end=membership_model.add_months(TODAY, 1))
        response = self.admin.post(f"/memberships/{ms}/status", data={"new_status": "active"}, follow_redirects=True)
        self.assertIn(b"after its first payment", response.data)
        self.assertEqual(q("SELECT status FROM memberships WHERE membership_id=?", ms)[0]["status"], "pending")
        check = attendance_model.validate_checkin(member)
        self.assertFalse(check["ok"])
        self.assertIn("Payment Required", check["reason"])

    def test_activate_button_is_not_offered(self):
        """The Memberships page shows no Activate button for a pending membership"""
        member = make_member("B005B")
        ms = make_membership(member, "pending", start=TODAY, end=membership_model.add_months(TODAY, 1))
        page = self.admin.get("/memberships/").data.decode()
        row = page.split(f'action="/memberships/{ms}/status"')
        self.assertEqual(len(row), 2, "the pending membership should have exactly one status button (Cancel)")
        self.assertIn('value="cancelled"', row[1].split("</form>")[0])
        self.assertNotIn('value="active"', row[1].split("</tr>")[0])

    def test_first_payment_still_activates(self):
        """The correct route still works: the first payment activates the membership and the member can check in"""
        member = make_member("B005C")
        ms = make_membership(member, "pending", start=TODAY, end=membership_model.add_months(TODAY, 1))
        payment_model.record_payment(ms, 1, "1000")
        self.assertEqual(q("SELECT status FROM memberships WHERE membership_id=?", ms)[0]["status"], "active")
        self.assertTrue(attendance_model.validate_checkin(member)["ok"])

    def test_pending_can_still_be_cancelled(self):
        """A pending membership can still be cancelled"""
        member = make_member("B005D")
        ms = make_membership(member, "pending", start=TODAY, end=membership_model.add_months(TODAY, 1))
        self.assertTrue(membership_model.change_status(ms, "cancelled")[0])


# ------------------------------------------------------------------------------------------------
class TestB006ForgottenCheckout(unittest.TestCase):
    """B006 Attendance (High): a forgotten check-out no longer blocks the next visit"""

    def test_old_open_visit_is_closed_and_member_can_check_in(self):
        """A visit open for 14 hours is closed (duration unknown) and the member may check in again"""
        member = make_member("B006A")
        ms = make_membership(member)
        visit = open_visit(member, ms, hours_ago=14)
        check = attendance_model.validate_checkin(member)
        self.assertTrue(check["ok"], check["reason"])
        row = q("SELECT * FROM attendance WHERE attendance_id=?", visit)[0]
        self.assertEqual(row["check_out_time"], row["check_in_time"])
        self.assertIsNone(row["duration_minutes"])

    def test_recent_open_visit_is_kept(self):
        """A visit open for 2 hours is a real visit: check-in is still refused as Already Checked In"""
        member = make_member("B006B")
        ms = make_membership(member)
        visit = open_visit(member, ms, hours_ago=2)
        self.assertIn("Already Checked In", attendance_model.validate_checkin(member)["reason"])
        self.assertIsNone(q("SELECT check_out_time FROM attendance WHERE attendance_id=?", visit)[0]["check_out_time"])

    def test_dashboard_does_not_count_forgotten_visits(self):
        """'Inside now' on the dashboard ignores visits left open for more than 12 hours"""
        before = dashboard_model.dashboard_data()["kpi"]["inside_now"]
        member = make_member("B006C")
        open_visit(member, make_membership(member), hours_ago=30)
        self.assertEqual(dashboard_model.dashboard_data()["kpi"]["inside_now"], before)

    def test_check_out_page_does_not_list_forgotten_visits(self):
        """The check-out list shows only real, current visits"""
        member = make_member("B006D")
        visit = open_visit(member, make_membership(member), hours_ago=20)
        self.assertNotIn(visit, [v["attendance_id"] for v in attendance_model.list_open_visits()])

    def test_history_shows_not_recorded_and_averages_ignore_it(self):
        """The history page says 'Not recorded' and the average duration is not distorted"""
        member = make_member("B006E")
        ms = make_membership(member)
        open_visit(member, ms, hours_ago=40)
        good_in = (NOW - timedelta(days=1)).strftime("%Y-%m-%d %H:%M:%S")
        good_out = (NOW - timedelta(days=1) + timedelta(minutes=60)).strftime("%Y-%m-%d %H:%M:%S")
        run("INSERT INTO attendance (member_id, membership_id, check_in_time, check_out_time, duration_minutes) "
            "VALUES (?,?,?,?,60)", member, ms, good_in, good_out)
        page = login("admin", "admin123").get(f"/attendance/history/{member}").data.decode()
        self.assertIn("Not recorded", page)
        self.assertIn("1 hr", page)          # average of the one known visit: 60 minutes


# ------------------------------------------------------------------------------------------------
class TestB007RenewedReminders(unittest.TestCase):
    """B007 Notifications (Medium): members who already renewed get no renewal reminders"""

    def test_renewal_stops_reminders_and_clears_unread_ones(self):
        """A 7-day reminder is created, then the member renews: the reminder is marked read and none is added"""
        member = make_member("B007A")
        old = make_membership(member, "active", start=TODAY - timedelta(days=25), end=TODAY + timedelta(days=5))
        notification_model.generate_notifications()
        self.assertEqual([(n["notification_type"], n["is_read"]) for n in notices(member)], [("7_days", 0)])
        plan = q("SELECT * FROM membership_plans WHERE plan_id = 1")[0]
        start, end = renewal_model.calculate_period(TODAY + timedelta(days=5), plan["duration_months"])
        renewal_model.save_renewal(member, plan, start, end)
        notification_model.generate_notifications(today=TODAY + timedelta(days=4))     # would be the 1-day reminder
        self.assertEqual([(n["notification_type"], n["is_read"]) for n in notices(member)], [("7_days", 1)])

    def test_old_expired_membership_gives_no_expired_notice(self):
        """A member with a current membership gets no 'has expired' notice for an old one"""
        member = make_member("B007B")
        make_membership(member, "expired", start=TODAY - timedelta(days=90), end=TODAY - timedelta(days=60))
        make_membership(member, "active", start=TODAY - timedelta(days=10), end=TODAY + timedelta(days=200))
        notification_model.generate_notifications()
        self.assertEqual(notices(member), [])

    def test_member_who_did_not_renew_is_still_told(self):
        """No over-correction: an expired membership with nothing newer still produces the expired notice"""
        member = make_member("B007C")
        make_membership(member, "expired", start=TODAY - timedelta(days=40), end=TODAY - timedelta(days=10))
        notification_model.generate_notifications()
        self.assertEqual([n["notification_type"] for n in notices(member)], ["expired"])

    def test_active_member_near_expiry_still_gets_reminder(self):
        """No over-correction: an active membership ending in 1 day with no renewal still gets its reminder"""
        member = make_member("B007D")
        make_membership(member, "active", start=TODAY - timedelta(days=29), end=TODAY + timedelta(days=1))
        notification_model.generate_notifications()
        self.assertEqual([n["notification_type"] for n in notices(member)], ["1_day"])


# ------------------------------------------------------------------------------------------------
class TestB008LocalDates(unittest.TestCase):
    """B008 Reports (Medium): dates follow the local clock, not SQLite's UTC clock"""

    def setUp(self):
        self.old_tz = os.environ.get("TZ")

    def tearDown(self):
        if self.old_tz is None:
            os.environ.pop("TZ", None)
        else:
            os.environ["TZ"] = self.old_tz
        if hasattr(time, "tzset"):
            time.tzset()

    def use_manila(self):
        if not hasattr(time, "tzset"):
            self.skipTest("time.tzset is not available on this system")
        os.environ["TZ"] = "Asia/Manila"
        time.tzset()
        if time.localtime().tm_gmtoff != 8 * 3600:
            self.skipTest("the Asia/Manila time zone is not installed")

    def test_membership_created_at_6am_manila_counts_on_that_day(self):
        """A membership stored as 22:00 UTC on 30 Nov (6 AM on 1 Dec in Manila) is a 1 Dec membership"""
        self.use_manila()
        member = make_member("B008A")
        ms = make_membership(member)
        run("UPDATE memberships SET created_at = '2031-11-30 22:00:00' WHERE membership_id = ?", ms)
        on_dec_1 = report_model.membership_report("new", "2031-12-01", "2031-12-01")["rows"]
        on_nov_30 = report_model.membership_report("new", "2031-11-30", "2031-11-30")["rows"]
        self.assertIn(ms, [r["membership_id"] for r in on_dec_1])
        self.assertNotIn(ms, [r["membership_id"] for r in on_nov_30])

    def test_notification_time_is_shown_in_local_time(self):
        """The Notifications page shows 04:00 (Manila) for a notice stored as 20:00 UTC"""
        self.use_manila()
        member = make_member("B008B")
        ms = make_membership(member, "active", end=TODAY + timedelta(days=3))
        nid = run("INSERT INTO notifications (member_id, membership_id, notification_type, message, created_at) "
                  "VALUES (?,?,'7_days','test','2031-11-30 20:00:00')", member, ms)
        shown = [n["created_at"] for n in notification_model.list_notifications() if n["notification_id"] == nid]
        self.assertEqual(shown, ["2031-12-01 04:00:00"])

    def test_new_member_gets_the_local_registration_date(self):
        """create_member stores Python's local date (SQLite's own default is the UTC date)"""
        form = {"first_name": "Local", "last_name": "Date", "gender": "Male", "date_of_birth": "1999-01-01",
                "contact_number": "09175550143", "email": "local.date@bug43.example", "address": "",
                "emergency_contact": "", "course_id": "1"}
        fake = mock.Mock(wraps=date)
        fake.today.return_value = date(2031, 5, 5)
        with mock.patch.object(member_model, "date", fake):
            member_id = member_model.create_member(form)
        self.assertEqual(q("SELECT registration_date FROM members WHERE member_id=?", member_id)[0]["registration_date"],
                         "2031-05-05")


# ------------------------------------------------------------------------------------------------
class TestCarriedBugs(unittest.TestCase):
    """B001-B004 (found in Lab 42): the earlier fixes still hold"""

    @classmethod
    def setUpClass(cls):
        cls.admin = login("admin", "admin123")

    def test_b001_mobile_viewport(self):
        """B001: every page declares a mobile viewport"""
        self.assertIn(b'name="viewport"', self.admin.get("/members/").data)

    def test_b002_leftover_test_page_is_gone(self):
        """B002: /db-test does not exist"""
        self.assertEqual(self.admin.get("/db-test").status_code, 404)

    def test_b003_cross_site_post_is_refused(self):
        """B003: a POST that comes from another website is refused"""
        response = self.admin.post("/notifications/read-all", headers={"Origin": "http://evil.example"})
        self.assertEqual(response.status_code, 403)

    def test_b004_browser_protection_headers(self):
        """B004: security headers are sent and private pages are not cached"""
        h = self.admin.get("/members/").headers
        self.assertEqual(h["X-Frame-Options"], "DENY")
        self.assertEqual(h["X-Content-Type-Options"], "nosniff")
        self.assertEqual(h["Cache-Control"], "no-store")


# ------------------------------------------------------------------------------------------------
class TestBugTracker(unittest.TestCase):
    """Bug Tracker: record, filter and update bugs (Administrator and Gym Manager only)"""

    @classmethod
    def setUpClass(cls):
        cls.admin = login("admin", "admin123")
        cls.manager = login("manager")

    def form(self, **changes):
        data = {"module": "Payments", "severity": "High", "problem": "Wrong balance after a part payment",
                "steps": "Pay 400 of 1000 twice", "root_cause": "", "resolution": "", "status": "Open",
                "retest": "Not retested", "found_in": "Lab 43", "fixed_in": ""}
        data.update(changes)
        return data

    def test_known_bugs_are_recorded(self):
        """B001-B009 are in the tracker; B001-B008 are Resolved with a Passed retest and B009 is Open"""
        rows = {r["bug_code"]: r for r in q("SELECT * FROM bugs")}
        for n in range(1, 10):
            self.assertIn(f"B{n:03d}", rows)
        for n in range(1, 9):
            self.assertEqual((rows[f"B{n:03d}"]["status"], rows[f"B{n:03d}"]["retest"]), ("Resolved", "Passed"))
        self.assertEqual(rows["B009"]["status"], "Open")

    def test_seeding_twice_adds_nothing(self):
        """Starting the app again does not duplicate or overwrite bugs"""
        before = q("SELECT COUNT(*) c FROM bugs")[0]["c"]
        bug_model.ensure_seed()
        self.assertEqual(q("SELECT COUNT(*) c FROM bugs")[0]["c"], before)

    def test_list_page_and_filters(self):
        """The page lists bugs; the status and severity filters narrow them"""
        page = self.admin.get("/bugs/").data.decode()
        self.assertIn("B005", page)
        open_only = self.admin.get("/bugs/?status=Open").data.decode()
        self.assertIn("B009", open_only)
        self.assertNotIn("B005", open_only)
        critical = self.admin.get("/bugs/?severity=Critical").data.decode()
        self.assertIn("B005", critical)
        self.assertNotIn("B009", critical)
        self.assertEqual(self.admin.get("/bugs/?status=zzz&severity=zzz&module=zzz").status_code, 200)

    def test_report_a_bug_gets_the_next_code(self):
        """A new bug gets the next Bxxx number and starts as Open"""
        last = max(int(r["bug_code"][1:]) for r in q("SELECT bug_code FROM bugs"))
        response = self.manager.post("/bugs/new", data=self.form(), follow_redirects=True)
        self.assertIn(f"B{last + 1:03d}".encode(), response.data)
        row = q("SELECT * FROM bugs WHERE bug_code = ?", f"B{last + 1:03d}")[0]
        self.assertEqual((row["status"], row["reported_by"]), ("Open", "Gym Manager"))

    def test_resolved_needs_resolution_and_passed_retest(self):
        """Resolved is refused without a resolution or without a Passed retest"""
        count = q("SELECT COUNT(*) c FROM bugs")[0]["c"]
        for data in (self.form(status="Resolved", retest="Passed"),
                     self.form(status="Resolved", resolution="Fixed the sum", retest="Not retested"),
                     self.form(problem="")):
            self.admin.post("/bugs/new", data=data)
        self.assertEqual(q("SELECT COUNT(*) c FROM bugs")[0]["c"], count)

    def test_update_a_bug_through_the_six_activities(self):
        """A bug goes from Open to Resolved with root cause, resolution and a Passed retest"""
        self.admin.post("/bugs/new", data=self.form(problem="Tracker update test"))
        bug = q("SELECT * FROM bugs WHERE problem = 'Tracker update test'")[0]
        response = self.admin.post(f"/bugs/{bug['bug_id']}/edit", follow_redirects=True, data=self.form(
            problem="Tracker update test", root_cause="Sum used the wrong column", resolution="Used amount_paid",
            retest="Passed", status="Resolved", fixed_in="Lab 43"))
        self.assertIn(b"updated", response.data)
        row = q("SELECT * FROM bugs WHERE bug_id = ?", bug["bug_id"])[0]
        self.assertEqual((row["status"], row["retest"], row["root_cause"]), ("Resolved", "Passed", "Sum used the wrong column"))

    def test_only_manager_roles_can_open_the_tracker(self):
        """Administrator and Gym Manager can open it; Receptionist, Cashier, Trainer and Report Officer get 403"""
        for user, expected in (("manager", 200), ("reception", 403), ("cashier", 403), ("trainer", 403), ("reports", 403)):
            client = login(user)
            self.assertEqual(client.get("/bugs/").status_code, expected, user)
            if expected == 403:
                self.assertEqual(client.post("/bugs/new", data=self.form()).status_code, 403, user)
        self.assertIn(b"Bug Tracker", self.admin.get("/members/").data)
        self.assertNotIn(b"Bug Tracker", login("reception").get("/members/").data)

    def test_bad_input_is_safe(self):
        """Unknown bug numbers redirect; HTML in a problem is shown as text"""
        self.assertEqual(self.admin.get("/bugs/99999/edit").status_code, 302)
        self.admin.post("/bugs/new", data=self.form(problem="<script>alert(1)</script>"))
        page = self.admin.get("/bugs/?q=alert").data.decode()
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertIn("&lt;script&gt;", page)


if __name__ == "__main__":
    unittest.main()
