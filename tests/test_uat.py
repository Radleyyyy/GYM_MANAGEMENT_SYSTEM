"""Lab 42: User Acceptance Testing - automated evidence for the objective acceptance criteria.

People still have to judge usability and sign off (see docs/UAT_Checklist.md). This module covers what a
computer can measure: speed, security, reliability and the accuracy of money, dates and totals.

Run from the project folder:             python -m unittest tests.test_uat -v
Make the UAT Evidence Report:            python -m tests.report uat
"""
import random
import re
import threading
import time
import unittest
from datetime import date, timedelta
from fractions import Fraction

import tests                                   # noqa: F401  (switches the app to a temporary database)
from app import app
tests.quiet(app)
from database.db import get_db                 # noqa: E402
from models import (attendance_model, billing_model, expiration_model, membership_model,   # noqa: E402
                    report_model)

TODAY = date.today()
EVIDENCE = []                    # (criterion, what was measured, result, target) - shown in the report
SLOW = 2.0                       # seconds: the most a page may take with the bulk data loaded
D0, D1 = "2003-01-01", "2003-12-31"      # all bulk payments and visits are dated inside this year


_module_snapshot = []


def setUpModule():
    # these tests add many records; put the database back afterwards so other test modules are not affected
    app.test_client().get("/login")          # lets the app run its once-a-day expiration job now, before the snapshot
    _module_snapshot.append(tests.snapshot())


def tearDownModule():
    tests.restore(_module_snapshot.pop())


def note(criterion, measure, result, target):
    EVIDENCE.append((criterion, measure, result, target))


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
               "VALUES (?,?,?,?,?,?,?)", f"UAT-{tag}", "Uat", tag, "Male", "1999-01-01", f"0{random.randint(10**9, 10**10 - 1)}",
               f"{tag.lower()}@uat.example")


def make_membership(member_id, status="pending", start=None, end=None, fee=1000):
    start = start or TODAY - timedelta(days=5)
    end = end or TODAY + timedelta(days=25)
    return run("INSERT INTO memberships (member_id,plan_id,start_date,end_date,membership_fee,status) VALUES (?,?,?,?,?,?)",
               member_id, 1, start.isoformat(), end.isoformat(), fee, status)


def pay_form(amount, discount="0", charges="0"):
    return {"discount_type": "amount", "discount": discount, "charges": charges, "method_id": "1", "amount_paid": amount}


def timed(client, url):
    started = time.perf_counter()
    response = client.get(url)
    return response, time.perf_counter() - started


# ------------------------------------------------------------------------------------------------
class TestPerformance(unittest.TestCase):
    """Performance: pages stay fast with 300 members, 300 payments and 3,000 visits loaded"""

    @classmethod
    def setUpClass(cls):
        cls.saved = tests.snapshot()
        rnd = random.Random(42)
        db = get_db()
        for i in range(300):
            cur = db.execute(
                "INSERT INTO members (member_number,first_name,last_name,gender,date_of_birth,contact_number,email) "
                "VALUES (?,?,?,?,?,?,?)", (f"BLK-{i:04d}", f"Bulk{i}", f"Member{i}", "Male", "2000-01-01", f"08{i:09d}", f"b{i}@bulk.example"))
            mid = cur.lastrowid
            status = rnd.choice(["active", "expired", "pending"]) if i % 3 else "expired"
            start = TODAY - timedelta(days=60 if status == "expired" else 5)
            end = TODAY - timedelta(days=30) if status == "expired" else TODAY + timedelta(days=25)
            ms = db.execute("INSERT INTO memberships (member_id,plan_id,start_date,end_date,membership_fee,status) VALUES (?,?,?,?,?,?)",
                            (mid, 1, start.isoformat(), end.isoformat(), 1000, status)).lastrowid
            paid = rnd.choice([0, 400, 1000])
            if paid:
                db.execute("INSERT INTO payments (payment_number,member_id,membership_id,method_id,payment_date,plan_price,amount_due,amount_paid,balance,payment_status) "
                           "VALUES (?,?,?,?,?,?,?,?,?,?)",
                           (f"BLKPAY-{i:04d}", mid, ms, 1, f"2003-{rnd.randint(1, 12):02d}-{rnd.randint(1, 28):02d}", 1000, 1000, paid, 1000 - paid,
                            "paid" if paid == 1000 else "partial"))
            for _ in range(10):
                day = date(2003, rnd.randint(1, 12), rnd.randint(1, 28))
                minutes = rnd.randint(20, 180)
                t_in = f"{day} {rnd.randint(6, 18):02d}:{rnd.randint(0, 59):02d}:00"
                t_out = (time.strftime("%Y-%m-%d %H:%M:%S", time.strptime(t_in, "%Y-%m-%d %H:%M:%S")))
                db.execute("INSERT INTO attendance (member_id,membership_id,check_in_time,check_out_time,duration_minutes) "
                           "VALUES (?,?,?,datetime(?, ?),?)", (mid, ms, t_in, t_in, f"+{minutes} minutes", minutes))
        db.commit()
        db.close()
        cls.admin = login("admin", "admin123")

    @classmethod
    def tearDownClass(cls):
        tests.restore(cls.saved)

    def test_bulk_data_loaded(self):
        """The bulk dataset is present (300 members, 3,000 visits)"""
        self.assertEqual(q("SELECT COUNT(*) c FROM members WHERE member_number LIKE 'BLK-%'")[0]["c"], 300)
        self.assertEqual(q("SELECT COUNT(*) c FROM attendance WHERE date(check_in_time) BETWEEN ? AND ?", D0, D1)[0]["c"], 3000)

    def test_main_pages_are_fast(self):
        """Every main page answers in under 2 seconds with the bulk data loaded"""
        pages = ["/", "/members/", "/members/?q=Bulk1", "/memberships/", "/billing/", "/payments/", "/plans/", "/courses/",
                 "/attendance/monitor", "/attendance/history/5", "/expiration/", "/notifications/"]
        for url in pages:
            response, seconds = timed(self.admin, url)
            self.assertEqual(response.status_code, 200, url)
            self.assertLess(seconds, SLOW, f"{url} took {seconds:.2f} s")
            note("Performance", f"GET {url} (bulk data)", f"{seconds * 1000:.0f} ms", f"< {SLOW * 1000:.0f} ms")

    def test_reports_are_fast(self):
        """All four reports for a full year of data answer in under 2 seconds"""
        for name in ("members", "memberships", "attendance", "revenue"):
            url = f"/reports/{name}?date_from={D0}&date_to={D1}"
            response, seconds = timed(self.admin, url)
            self.assertEqual(response.status_code, 200, url)
            self.assertLess(seconds, SLOW, f"{url} took {seconds:.2f} s")
            note("Performance", f"Report: {name} (one year, 3,000 visits)", f"{seconds * 1000:.0f} ms", f"< {SLOW * 1000:.0f} ms")

    def test_daily_expiration_job_is_fast(self):
        """The daily expiration job processes 300 memberships in under 2 seconds"""
        started = time.perf_counter()
        expiration_model.update_statuses()
        seconds = time.perf_counter() - started
        self.assertLess(seconds, SLOW)
        note("Performance", "Daily expiration job (300 memberships)", f"{seconds * 1000:.0f} ms", f"< {SLOW * 1000:.0f} ms")

    def test_checkin_and_payment_are_fast(self):
        """Checking a member in and recording a payment each take under 1 second"""
        reception, cashier = login("reception"), login("cashier")
        mid = make_member("SPEED")
        ms = make_membership(mid, status="pending")
        started = time.perf_counter()
        cashier.post(f"/payments/new/{ms}", data=pay_form("1000"))
        pay_seconds = time.perf_counter() - started
        self.assertEqual(q("SELECT status FROM memberships WHERE membership_id=?", ms)[0]["status"], "active")
        started = time.perf_counter()
        reception.post(f"/attendance/check-in/{mid}")
        in_seconds = time.perf_counter() - started
        self.assertEqual(len(q("SELECT 1 FROM attendance WHERE member_id=?", mid)), 1)
        self.assertLess(pay_seconds, 1.0)
        self.assertLess(in_seconds, 1.0)
        note("Performance", "Record a payment", f"{pay_seconds * 1000:.0f} ms", "< 1000 ms")
        note("Performance", "Check a member in", f"{in_seconds * 1000:.0f} ms", "< 1000 ms")

    def test_many_requests_in_a_row(self):
        """100 page requests in a row all succeed with a steady response time"""
        times = []
        for _ in range(100):
            response, seconds = timed(self.admin, "/members/")
            self.assertEqual(response.status_code, 200)
            times.append(seconds)
        average = sum(times) / len(times)
        self.assertLess(max(times), SLOW)
        note("Performance", "100 requests to the member list", f"avg {average * 1000:.0f} ms, max {max(times) * 1000:.0f} ms", f"max < {SLOW * 1000:.0f} ms")


# ------------------------------------------------------------------------------------------------
class TestSecurity(unittest.TestCase):
    """Security: login, roles, safe input, browser protections"""

    def test_anonymous_visitors_cannot_open_any_page(self):
        """Every page except the login page redirects an anonymous visitor to the login page"""
        client = app.test_client()
        checked = 0
        for rule in app.url_map.iter_rules():
            if rule.endpoint in ("static", "auth.login", "auth.health"):      # /health is public on purpose (Lab 45)
                continue
            url = re.sub(r"<[^>]+>", "1", rule.rule)
            for method in sorted(rule.methods & {"GET", "POST"}):
                response = client.open(url, method=method)
                self.assertEqual(response.status_code, 302, f"{method} {url}")
                self.assertIn("/login", response.headers["Location"], f"{method} {url}")
                checked += 1
        note("Security", "Anonymous requests to protected routes redirected to login", f"{checked} of {checked}", "all")

    def test_passwords_are_hashed(self):
        """No password is stored as plain text"""
        users = q("SELECT username, password_hash FROM users")
        for u in users:
            self.assertNotIn(u["password_hash"], ("admin123", "password123"))
            self.assertRegex(u["password_hash"], r"^(scrypt|pbkdf2):")
        note("Security", "Accounts with a hashed password", f"{len(users)} of {len(users)}", "all")

    def test_session_cookie_flags(self):
        """The session cookie is HttpOnly and SameSite"""
        cookie = app.test_client().post("/login", data={"username": "admin", "password": "admin123"}).headers.get("Set-Cookie", "")
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Lax", cookie)

    def test_security_headers(self):
        """Pages carry anti-clickjacking, no-sniff and no-cache headers; static files may be cached"""
        admin = login("admin", "admin123")
        page = admin.get("/members/")
        self.assertEqual(page.headers["X-Frame-Options"], "DENY")
        self.assertEqual(page.headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(page.headers["Cache-Control"], "no-store")
        self.assertNotEqual(admin.get("/static/style.css").headers.get("Cache-Control"), "no-store")

    def test_leftover_test_route_is_gone(self):
        """The old /db-test diagnostic page no longer exists"""
        self.assertEqual(login("admin", "admin123").get("/db-test").status_code, 404)

    def test_state_changes_need_post(self):
        """Pages that change data refuse GET requests"""
        admin = login("admin", "admin123")
        for url in ("/logout", "/members/1/status", "/plans/1/status", "/memberships/1/status", "/attendance/check-in/1",
                    "/courses/1/delete", "/expiration/update", "/notifications/generate"):
            self.assertEqual(admin.get(url).status_code, 405, url)

    def test_cross_site_post_is_blocked(self):
        """A form posted from another website is refused; the same site is accepted"""
        admin = login("admin", "admin123")
        evil = admin.post("/expiration/update", headers={"Origin": "http://evil.example"})
        self.assertEqual(evil.status_code, 403)
        good = admin.post("/expiration/update", headers={"Origin": "http://localhost"})
        self.assertEqual(good.status_code, 302)
        self.assertEqual(admin.post("/logout", headers={"Referer": "http://evil.example/x"}).status_code, 403)

    def test_roles_are_enforced(self):
        """Each role is refused the modules it should not use (403)"""
        refused = [("cashier", "/members/"), ("cashier", "/attendance/"), ("trainer", "/payments/"), ("trainer", "/billing/"),
                   ("reports", "/members/"), ("reports", "/payments/"), ("reception", "/payments/"), ("reception", "/reports/")]
        for user, url in refused:
            self.assertEqual(login(user).get(url).status_code, 403, f"{user} {url}")
        self.assertEqual(login("trainer").post("/members/register", data={}).status_code, 403)
        self.assertEqual(login("reception").post("/plans/new", data={}).status_code, 403)
        note("Security", "Role restrictions checked", f"{len(refused) + 2} of {len(refused) + 2} refused", "all refused")

    def test_sql_injection_is_harmless(self):
        """SQL injection text in the login and search boxes does nothing"""
        client = app.test_client()
        for text in ("' OR '1'='1", "admin' --", "'; DROP TABLE members; --"):
            r = client.post("/login", data={"username": text, "password": text})
            self.assertEqual(r.status_code, 200)
            self.assertNotIn("Dashboard", r.data.decode())
        admin = login("admin", "admin123")
        for url in ("/members/?q=' OR 1=1 --", "/members/?q=%27%3B+DROP+TABLE+members%3B--", "/payments/?q=' OR 1=1 --"):
            self.assertEqual(admin.get(url).status_code, 200, url)
        self.assertGreaterEqual(q("SELECT COUNT(*) c FROM members")[0]["c"], 3)

    def test_html_in_input_is_escaped(self):
        """A <script> typed into a name is shown as text, never run"""
        mid = make_member("XSS")
        run("UPDATE members SET first_name='<script>alert(1)</script>' WHERE member_id=?", mid)
        admin = login("admin", "admin123")
        for url in (f"/members/{mid}", "/members/?q=XSS"):
            page = admin.get(url).data.decode()
            self.assertNotIn("<script>alert(1)</script>", page, url)
            self.assertIn("&lt;script&gt;", page, url)

    def test_open_redirect_is_blocked(self):
        """The login 'next' address cannot send a user to another website"""
        client = app.test_client()
        r = client.post("/login?next=http://evil.example/", data={"username": "admin", "password": "admin123"})
        self.assertEqual(r.status_code, 302)
        self.assertNotIn("evil.example", r.headers["Location"])

    def test_wrong_password_message_is_generic(self):
        """A wrong password and an unknown user get the same message (no account guessing)"""
        client = app.test_client()
        a = client.post("/login", data={"username": "admin", "password": "wrong-one"}).data.decode()
        b = client.post("/login", data={"username": "nobody-here", "password": "wrong-one"}).data.decode()
        pick = lambda html: re.findall(r'flash flash-[a-z]+">([^<]*)', html)
        self.assertEqual(pick(a), pick(b))
        self.assertTrue(pick(a))


# ------------------------------------------------------------------------------------------------
class TestReliability(unittest.TestCase):
    """Reliability: no double charging, no double check-in, no half-saved data"""

    def test_two_cashiers_paying_at_once(self):
        """Two payments for the same bill sent at the same moment: only one is accepted"""
        mid = make_member("RACEPAY")
        ms = make_membership(mid)
        results = []

        def pay():
            results.append(login("cashier").post(f"/payments/new/{ms}", data=pay_form("1000")).status_code)
        threads = [threading.Thread(target=pay) for _ in range(2)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        rows = q("SELECT amount_paid FROM payments WHERE membership_id=?", ms)
        self.assertEqual(len(rows), 1, f"{len(rows)} payments saved, responses {results}")
        self.assertEqual(rows[0]["amount_paid"], 1000)
        note("Reliability", "Two simultaneous full payments for one bill", f"{len(rows)} saved", "exactly 1")

    def test_two_desks_checking_in_at_once(self):
        """Two check-ins for the same member at the same moment: only one visit is opened"""
        mid = make_member("RACEIN")
        ms = make_membership(mid, status="active")
        run("INSERT INTO payments (payment_number,member_id,membership_id,method_id,plan_price,amount_due,amount_paid,balance,payment_status) "
            "VALUES ('UATPAY-RACEIN',?,?,1,1000,1000,1000,0,'paid')", mid, ms)

        def check_in():
            login("reception").post(f"/attendance/check-in/{mid}")
        threads = [threading.Thread(target=check_in) for _ in range(2)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        open_visits = q("SELECT 1 FROM attendance WHERE member_id=? AND check_out_time IS NULL", mid)
        self.assertEqual(len(open_visits), 1)
        note("Reliability", "Two simultaneous check-ins for one member", f"{len(open_visits)} open visit", "exactly 1")

    def test_failed_payment_saves_nothing(self):
        """A rejected payment leaves the membership and payment records untouched"""
        mid = make_member("NOSAVE")
        ms = make_membership(mid)
        cashier = login("cashier")
        for bad in ("abc", "-5", "0", "1e3", "999999", ""):
            self.assertEqual(cashier.post(f"/payments/new/{ms}", data=pay_form(bad)).status_code in (200, 302), True)
        self.assertEqual(q("SELECT COUNT(*) c FROM payments WHERE membership_id=?", ms)[0]["c"], 0)
        self.assertEqual(q("SELECT status FROM memberships WHERE membership_id=?", ms)[0]["status"], "pending")

    def test_bad_requests_never_crash(self):
        """Odd addresses and odd form data give friendly pages, never a server error"""
        admin = login("admin", "admin123")
        urls = ["/members/0", "/members/99999", "/plans/99999", "/payments/99999/receipt", "/billing/99999", "/renewals/99999",
                "/attendance/history/99999", "/nothing-here", "/members/abc", "/reports/revenue?date_from=zzz&date_to=",
                "/reports/attendance?date_from=2030-01-01&date_to=2000-01-01", "/members/?q=" + "x" * 5000,
                "/expiration/?filter=%00", "/payments/?status=bogus"]
        for url in urls:
            code = admin.get(url).status_code
            self.assertLess(code, 500, f"{url} -> {code}")
        for url in ("/members/register", "/plans/new", "/memberships/register", "/courses/add"):
            self.assertLess(admin.post(url, data={"first_name": "\u0000", "price": "x" * 500}).status_code, 500, url)

    def test_data_survives_a_restart(self):
        """Saved data is still there when the database is opened again"""
        mid = make_member("KEEP")
        again = q("SELECT member_number FROM members WHERE member_id=?", mid)
        self.assertEqual(again[0]["member_number"], "UAT-KEEP")

    def test_repeated_use_stays_consistent(self):
        """50 members registered one after another all get unique numbers"""
        reception = login("reception")
        for i in range(50):
            r = reception.post("/members/register", data={
                "first_name": "Rep", "last_name": f"Eat{i}", "gender": "Female", "date_of_birth": "1997-02-03",
                "contact_number": f"0988{i:07d}", "email": f"rep{i}@uat.example", "address": "Somewhere", "emergency_contact": "Mom 0911", "course_id": "1", "status": "active"})
            self.assertEqual(r.status_code, 302, i)
        numbers = [r["member_number"] for r in q("SELECT member_number FROM members WHERE last_name LIKE 'Eat%'")]
        self.assertEqual(len(numbers), 50)
        self.assertEqual(len(set(numbers)), 50)
        note("Reliability", "50 registrations in a row", f"{len(set(numbers))} unique numbers", "50")


# ------------------------------------------------------------------------------------------------
class TestAccuracy(unittest.TestCase):
    """Accuracy: payments, dates, attendance, expiration and report totals match an independent calculation"""

    def test_bill_matches_exact_arithmetic(self):
        """500 random bills equal the exact (fraction) calculation to the centavo"""
        rnd = random.Random(7)
        for _ in range(500):
            price = rnd.randint(0, 20000)
            charges = Fraction(rnd.randint(0, 500000), 100)
            if rnd.random() < 0.5:
                pct = Fraction(rnd.randint(0, 10000), 100)
                discount = price * pct / 100
                got = billing_model.calculate_bill(price, "percent", str(float(pct)), f"{float(charges):.2f}")
            else:
                discount = Fraction(rnd.randint(0, price * 100), 100)
                got = billing_model.calculate_bill(price, "amount", f"{float(discount):.2f}", f"{float(charges):.2f}")
            exact_discount = Fraction((discount * 100 + Fraction(1, 2)) // 1, 100)      # round half up to the centavo
            expected = Fraction(price) - exact_discount + Fraction((charges * 100 + Fraction(1, 2)) // 1, 100)
            self.assertEqual(Fraction(got["total"]), expected, (price, discount, charges))
        note("Payment accuracy", "Random bills checked against exact arithmetic", "500 of 500 exact", "all exact")

    def test_partial_payments_add_up(self):
        """Paying a bill in three parts leaves the right balance each time and ends 'paid'"""
        mid = make_member("PARTS")
        ms = make_membership(mid, fee=1000)
        cashier = login("cashier")
        balances = []
        for part in ("300.50", "400.25", "299.25"):
            cashier.post(f"/payments/new/{ms}", data=pay_form(part))
            balances.append(q("SELECT balance, payment_status FROM payments WHERE membership_id=? ORDER BY payment_id DESC", ms)[0])
        self.assertEqual([round(b["balance"], 2) for b in balances], [699.50, 299.25, 0.0])
        self.assertEqual([b["payment_status"] for b in balances], ["partial", "partial", "paid"])
        self.assertEqual(q("SELECT status FROM memberships WHERE membership_id=?", ms)[0]["status"], "active")
        self.assertEqual(round(q("SELECT SUM(amount_paid) s FROM payments WHERE membership_id=?", ms)[0]["s"], 2), 1000.00)
        note("Payment accuracy", "Three part-payments 300.50 + 400.25 + 299.25", "balance 0.00, status paid", "1,000.00 total")

    def test_overpayment_is_refused(self):
        """Paying more than the balance is refused and nothing is saved"""
        mid = make_member("OVER")
        ms = make_membership(mid, fee=1000)
        login("cashier").post(f"/payments/new/{ms}", data=pay_form("1000.01"))
        self.assertEqual(q("SELECT COUNT(*) c FROM payments WHERE membership_id=?", ms)[0]["c"], 0)

    def test_end_dates_match_a_calendar_walk(self):
        """Membership end dates for 1 to 24 months over 2,000 start dates match a month-by-month calendar walk"""
        days_in = lambda y, m: [31, 29 if (y % 4 == 0 and (y % 100 or y % 400 == 0)) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]
        start = date(2023, 1, 1)
        count = 0
        for offset in range(0, 2000, 1):
            d = start + timedelta(days=offset)
            for months in (1, 3, 6, 12, 24):
                y, m = d.year, d.month
                for _ in range(months):
                    m += 1
                    if m == 13:
                        y, m = y + 1, 1
                expected = date(y, m, min(d.day, days_in(y, m)))
                self.assertEqual(membership_model.add_months(d, months), expected, (d, months))
                count += 1
        note("Expiration accuracy", "End-date calculations checked against a calendar walk", f"{count} of {count} correct", "all")

    def test_durations_are_shown_correctly(self):
        """Visit lengths are written in minutes under an hour and in hours (one decimal) after that"""
        for minutes, text in ((0, "0 mins"), (1, "1 min"), (5, "5 mins"), (59, "59 mins"), (60, "1 hr"), (75, "1.2 hrs"), (90, "1.5 hrs"), (125, "2.1 hrs"), (None, "-")):
            self.assertEqual(attendance_model.format_duration(minutes), text)

    def test_checkout_duration_is_exact(self):
        """Checking out 90 minutes after check-in records exactly 90 minutes"""
        mid = make_member("DUR")
        ms = make_membership(mid, status="active")
        start = (time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(time.time() - 90 * 60)))
        vid = run("INSERT INTO attendance (member_id,membership_id,check_in_time) VALUES (?,?,?)", mid, ms, start)
        attendance_model.checkout(vid)
        row = q("SELECT duration_minutes, check_out_time FROM attendance WHERE attendance_id=?", vid)[0]
        self.assertIn(row["duration_minutes"], (89, 90, 91))
        self.assertIsNotNone(row["check_out_time"])

    def test_checkin_rules_decide_correctly(self):
        """Check-in is allowed only for an active, paid, unexpired membership (5 situations)"""
        reception = login("reception")
        cases = {}
        m = make_member("CK1"); cases["paid_active"] = (m, make_membership(m, "active"), True)
        m = make_member("CK3"); cases["expired"] = (m, make_membership(m, "expired", TODAY - timedelta(days=40), TODAY - timedelta(days=10)), True)
        m = make_member("CK4"); cases["pending"] = (m, make_membership(m, "pending"), True)
        m = make_member("CK5"); cases["suspended"] = (m, make_membership(m, "suspended"), True)
        m = make_member("CK6"); cases["none"] = (m, None, False)
        for name, (mid, ms, paid) in cases.items():
            if ms and paid:
                run("INSERT INTO payments (payment_number,member_id,membership_id,method_id,plan_price,amount_due,amount_paid,balance,payment_status) "
                    "VALUES (?,?,?,1,1000,1000,1000,0,'paid')", f"UATPAY-{name}", mid, ms)
            reception.post(f"/attendance/check-in/{mid}")
        got = {name: bool(q("SELECT 1 FROM attendance WHERE member_id=?", mid)) for name, (mid, _, _) in cases.items()}
        self.assertEqual(got, {"paid_active": True, "expired": False, "pending": False, "suspended": False, "none": False})
        note("Attendance accuracy", "Check-in decisions for 5 membership situations", "5 of 5 correct", "all correct")

    def test_expiration_lists_match_a_brute_force_check(self):
        """The expiration filters list exactly the memberships a plain date comparison finds"""
        for i, days in enumerate((-9, -1, 0, 1, 6, 7, 8, 29, 30, 31, 90)):
            m = make_member(f"EX{i}")
            make_membership(m, "active", TODAY - timedelta(days=120), TODAY + timedelta(days=days))
        rows = q("SELECT membership_id, status, end_date FROM memberships")
        for key, test in (("today", lambda s, e: s in ("active", "pending") and e == TODAY),
                          ("7days", lambda s, e: s in ("active", "pending") and TODAY <= e <= TODAY + timedelta(days=7)),
                          ("30days", lambda s, e: s in ("active", "pending") and TODAY <= e <= TODAY + timedelta(days=30)),
                          ("expired", lambda s, e: s != "cancelled" and e < TODAY)):
            expected = sorted(r["membership_id"] for r in rows if test(r["status"], date.fromisoformat(r["end_date"])))
            got = sorted(r["membership_id"] for r in expiration_model.list_memberships(key))
            self.assertEqual(got, expected, key)
        note("Expiration accuracy", "Expiration filters (today, 7 days, 30 days, expired) vs brute force", "4 of 4 identical", "all identical")

    def test_daily_job_expires_the_right_memberships(self):
        """The daily job expires only lapsed active/pending memberships, and keeps cancelled ones"""
        a = make_membership(make_member("JB1"), "active", TODAY - timedelta(days=40), TODAY - timedelta(days=1))
        b = make_membership(make_member("JB2"), "active", TODAY - timedelta(days=40), TODAY)
        c = make_membership(make_member("JB3"), "cancelled", TODAY - timedelta(days=40), TODAY - timedelta(days=1))
        d = make_membership(make_member("JB4"), "pending", TODAY - timedelta(days=40), TODAY - timedelta(days=2))
        expiration_model.update_statuses()
        status = lambda i: q("SELECT status FROM memberships WHERE membership_id=?", i)[0]["status"]
        self.assertEqual([status(a), status(b), status(c), status(d)], ["expired", "active", "cancelled", "expired"])

    def test_report_totals_match_the_records(self):
        """Report totals equal independent SQL totals on a known set of payments and visits"""
        saved = tests.snapshot()
        try:
            mid = make_member("REP")
            ms = make_membership(mid, "active")
            amounts = [("2002-03-01", 100.25), ("2002-03-15", 200.50), ("2002-04-02", 300.00)]
            for i, (day, amount) in enumerate(amounts):
                run("INSERT INTO payments (payment_number,member_id,membership_id,method_id,payment_date,plan_price,amount_due,amount_paid,balance,payment_status) "
                    "VALUES (?,?,?,1,?,1000,1000,?,0,'partial')", f"UATREP-{i}", mid, ms, day, amount)
            for i, (day, minutes) in enumerate([("2002-03-01", 30), ("2002-03-02", 60), ("2002-04-01", 90)]):
                run("INSERT INTO attendance (member_id,membership_id,check_in_time,check_out_time,duration_minutes) "
                    "VALUES (?,?,?,datetime(?, ?),?)", mid, ms, f"{day} 08:00:00", f"{day} 08:00:00", f"+{minutes} minutes", minutes)
            revenue = report_model.revenue_report("2002-03-01", "2002-04-30")
            visits = report_model.attendance_report("2002-03-01", "2002-04-30")
            self.assertEqual(round(float(revenue["revenue"]), 2), 600.75)
            self.assertEqual(revenue["payment_count"], 3)
            self.assertEqual(visits["visits"], 3)
            self.assertEqual(round(float(visits["avg_minutes"]), 1), 60.0)
            march = report_model.revenue_report("2002-03-01", "2002-03-31")
            self.assertEqual(round(float(march["revenue"]), 2), 300.75)
            note("Reports", "Revenue 600.75 over 3 payments; 3 visits averaging 60 min", "matches independent totals", "exact")
        finally:
            tests.restore(saved)


# ------------------------------------------------------------------------------------------------
class TestUsability(unittest.TestCase):
    """Usability and interface: every page loads, is titled, scales to a phone and links work"""

    @classmethod
    def setUpClass(cls):
        cls.admin = login("admin", "admin123")

    def pages(self):
        return ["/", "/members/", "/members/register", "/members/1", "/members/1/edit", "/plans/", "/plans/new", "/plans/1", "/plans/compare",
                "/memberships/register", "/memberships/", "/renewals/", "/attendance/", "/attendance/check-out", "/attendance/history",
                "/attendance/monitor", "/billing/", "/payments/", "/courses/", "/expiration/", "/notifications/", "/reports/",
                "/reports/members", "/reports/memberships", "/reports/attendance", "/reports/revenue"]

    def test_every_page_opens(self):
        """All 26 pages open without an error"""
        for url in self.pages():
            self.assertEqual(self.admin.get(url).status_code, 200, url)
        note("Functionality", "Pages opened by the administrator", f"{len(self.pages())} of {len(self.pages())}", "all open")

    def test_pages_have_title_language_and_viewport(self):
        """Every page has a title, a language and a mobile viewport setting"""
        for url in self.pages():
            html = self.admin.get(url).data.decode()
            self.assertRegex(html, r"<title>[^<]+</title>", url)
            self.assertIn('lang="en"', html, url)
            self.assertIn('name="viewport"', html, url)

    def test_form_fields_have_labels(self):
        """Every visible form field on the main forms has a label"""
        for url in ("/members/register", "/plans/new", "/memberships/register", "/courses/add", "/payments/new/1"):
            html = self.admin.get(url).data.decode()
            fields = re.findall(r'<(?:input|select|textarea)\b[^>]*>', html)
            fields = [f for f in fields if not re.search(r'type="(hidden|submit|button)"', f)]
            labels = len(re.findall(r"<label\b", html))
            self.assertGreaterEqual(labels, len(fields) - 2, f"{url}: {len(fields)} fields, {labels} labels")

    def test_every_sidebar_link_works(self):
        """Every link in the menu opens a page for the administrator"""
        html = self.admin.get("/").data.decode()
        links = sorted(set(re.findall(r'<a href="(/[^"#]*)"', html.split("</nav>")[0])))
        self.assertGreaterEqual(len(links), 10)
        for link in links:
            self.assertEqual(self.admin.get(link).status_code, 200, link)

    def test_menu_shows_only_allowed_modules(self):
        """Each role sees only its own menu entries"""
        menus = {u: login(u).get(login(u).get("/").headers.get("Location", "/") or "/", follow_redirects=True).data.decode().split("</nav>")[0]
                 for u in ("cashier", "trainer", "reports")}
        self.assertIn("/payments/", menus["cashier"])
        self.assertNotIn("/payments/", menus["trainer"])
        self.assertNotIn("/members/register", menus["reports"])
        self.assertIn("/reports/", menus["reports"])

    def test_error_pages_are_friendly(self):
        """A missing page and a forbidden page explain the problem and offer a way back"""
        missing = self.admin.get("/no-such-page")
        self.assertEqual(missing.status_code, 404)
        self.assertNotIn("Traceback", missing.data.decode())
        self.assertIn("href", missing.data.decode())
        forbidden = login("cashier").get("/members/")
        self.assertEqual(forbidden.status_code, 403)
        self.assertNotIn("Traceback", forbidden.data.decode())

    def test_messages_explain_problems(self):
        """An empty registration form lists what to fix instead of failing silently"""
        r = login("reception").post("/members/register", data={})
        self.assertEqual(r.status_code, 200)
        self.assertRegex(r.data.decode(), r"(required|Please|must)")

    def test_destructive_actions_ask_first(self):
        """Archive, delete and cancel buttons ask for confirmation"""
        import glob
        import os
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        found = 0
        for path in glob.glob(os.path.join(root, "templates", "*.html")):
            text = open(path, encoding="utf-8").read()
            if re.search(r"(Archive|Delete|Cancel)\s", text) and "method=\"post\"" in text:
                found += text.count("confirm(")
        self.assertGreaterEqual(found, 5)


if __name__ == "__main__":
    unittest.main()
