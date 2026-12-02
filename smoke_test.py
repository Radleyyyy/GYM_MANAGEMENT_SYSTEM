"""Lab 45, Part B: deployment test of the 10 main functions.

  python smoke_test.py                        Full test on a TEMPORARY COPY of your database (safe, nothing is kept)
  python smoke_test.py --url https://YOUR-APP.onrender.com
                                              READ-ONLY test of the running system: logs in, opens every main page,
                                              and checks health and browser protections. Creates no data.
  python smoke_test.py --url https://... --full
                                              Also creates ONE clearly named "Smoke Test" member, plan, membership,
                                              payment and visit on the running system (you are asked to confirm).
  Add  --report FILE.md  to save the results as a Markdown table.

The same steps run in every mode; only where the requests go (and whether data is written) differs.
Passwords are never put on the command line: set SMOKE_PASSWORD or type it when asked.
"""
import argparse
import getpass
import http.cookiejar
import os
import random
import re
import shutil
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime


# ------------------------------------------------------------------------------------------------
# Two interchangeable clients: one talks to a running website, one to the app inside this process
# ------------------------------------------------------------------------------------------------
class Reply:
    def __init__(self, status, location, text, headers):
        self.status, self.location, self.text, self.headers = status, location, text, headers


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class RemoteClient:
    def __init__(self, base_url):
        self.base = base_url.rstrip("/")
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()), _NoRedirect)

    def request(self, method, path, data=None, follow=False):
        for _ in range(6):
            body = urllib.parse.urlencode(data).encode() if data is not None else None
            req = urllib.request.Request(self.base + path, data=body, method=method,
                                         headers={"User-Agent": "gym-smoke-test"})
            try:
                resp = self.opener.open(req, timeout=60)
            except urllib.error.HTTPError as e:
                resp = e
            text = resp.read().decode("utf-8", "replace")
            reply = Reply(resp.status if hasattr(resp, "status") else resp.code, resp.headers.get("Location"), text, resp.headers)
            if follow and reply.status in (301, 302, 303) and reply.location:
                method, data = "GET", None
                path = urllib.parse.urlparse(reply.location).path + (("?" + urllib.parse.urlparse(reply.location).query)
                                                                      if urllib.parse.urlparse(reply.location).query else "")
                continue
            return reply
        return reply


class LocalClient:
    def __init__(self, app):
        self.client = app.test_client()
        # in production the login cookie is "secure" (HTTPS only), so the test pretends to use HTTPS
        self.base_url = "https://localhost" if app.config.get("SESSION_COOKIE_SECURE") else "http://localhost"

    def request(self, method, path, data=None, follow=False):
        r = self.client.open(path, method=method, data=data, follow_redirects=follow, base_url=self.base_url)
        return Reply(r.status_code, r.headers.get("Location"), r.get_data(as_text=True), r.headers)


# ------------------------------------------------------------------------------------------------
def row_id(html, marker, pattern):
    """Find the table row that contains `marker` and return the first id matching `pattern` inside it."""
    for row in html.split("<tr")[1:]:
        if marker in row:
            m = re.search(pattern, row)
            if m:
                return int(m.group(1))
    return None


def row_has(html, marker, text):
    """Does the table row that contains `marker` also contain `text`?"""
    return any(marker in row and text in row for row in html.split("<tr")[1:])


def messages(reply):
    return " | ".join(re.findall(r'flash flash-[a-z]+">([^<]*)', reply.text))


class Smoke:
    PAGES = (("/", "Dashboard"), ("/members/", "Members"), ("/members/register", "Member registration form"),
             ("/plans/", "Plans"), ("/plans/new", "Plan registration form"), ("/memberships/", "Memberships"),
             ("/memberships/register", "Membership registration form"), ("/billing/", "Billing"),
             ("/payments/", "Payments"), ("/attendance/", "Attendance check-in"), ("/attendance/check-out", "Check-out"),
             ("/attendance/monitor", "Attendance monitor"), ("/expiration/", "Expiration monitor"),
             ("/renewals/", "Renewals"), ("/notifications/", "Notifications"), ("/reports/", "Reports"),
             ("/reports/members", "Member report"), ("/reports/memberships", "Membership report"),
             ("/reports/attendance", "Attendance report"), ("/reports/revenue", "Revenue report"),
             ("/users/", "User accounts"), ("/backup/", "Backup & Recovery"), ("/bugs/", "Bug Tracker"))

    def __init__(self, client, username, password, full, adjust=None):
        self.c, self.user, self.password, self.full, self.adjust = client, username, password, full, adjust
        self.results, self.ids = [], {}
        tag = f"{random.randint(0, 99999):05d}"
        self.tag = tag

    def record(self, n, name, ok, detail):
        self.results.append({"n": n, "name": name, "ok": bool(ok), "detail": detail})
        return ok

    # ---- the steps -----------------------------------------------------------------------------
    def step0_health(self):
        r = self.c.request("GET", "/health")
        h = self.c.request("GET", "/")      # anonymous: must be sent to the login page
        headers = {k.lower(): v for k, v in r.headers.items()}
        ok = (r.status == 200 and '"status":"ok"' in r.text.replace(" ", "").replace("\n", "")
              and h.status == 302 and "/login" in (h.location or "")
              and headers.get("x-frame-options") == "DENY" and headers.get("x-content-type-options") == "nosniff"
              and headers.get("cache-control") == "no-store")
        self.record(0, "System is running (health check, login required, browser protections)", ok,
                    f"/health {r.status}; anonymous visit {'redirected to login' if h.status == 302 else 'NOT protected'}")

    def step1_login(self):
        bad = self.c.request("POST", "/login", {"username": self.user, "password": "wrong-password-!"}, follow=True)
        refused = "Invalid username or password" in bad.text or "Too many failed attempts" in bad.text
        good = self.c.request("POST", "/login", {"username": self.user, "password": self.password}, follow=True)
        ok = refused and "Log Out" in good.text
        hint = " Use the https:// address: in production the login cookie works only over HTTPS." \
            if not ok and getattr(self.c, "base", "").startswith("http://") else ""
        self.record(1, "Login", ok, "wrong password refused, correct password accepted" if ok else
                    f"refused={refused}; after login: {messages(good) or good.status}.{hint}")
        return ok

    def step_pages(self):
        bad = []
        for path, label in self.PAGES:
            r = self.c.request("GET", path)
            if r.status != 200:
                bad.append(f"{label} ({path}) -> {r.status}")
        self.record(10, f"All {len(self.PAGES)} main pages open", not bad, "; ".join(bad) or f"{len(self.PAGES)} pages returned 200")

    def step2_member(self):
        contact, email = f"0999{random.randint(1000000, 9999999)}", f"smoke{self.tag}@example.com"
        r = self.c.request("POST", "/members/register", {
            "first_name": "Smoke", "last_name": f"Test{self.tag}", "gender": "Male", "date_of_birth": "1999-01-01",
            "contact_number": contact, "email": email, "address": "Smoke Test Street", "emergency_contact": "Smoke Contact 09990000000",
            "course_id": "1", "status": "active"})
        m = re.search(r"/members/success/(\d+)", r.location or "")
        if m:
            self.ids["member"] = int(m.group(1))
            page = self.c.request("GET", f"/members/{self.ids['member']}")
            self.ids["number"] = (re.search(r"GYM-\d{4,}", page.text) or [None])[0]
        self.record(2, "Member registration", bool(m) and bool(self.ids.get("number")),
                    f"member {self.ids.get('number')} saved" if m else messages(r) or f"status {r.status}")
        return bool(m)

    def step3_plan(self):
        code = f"SM{self.tag}"
        r = self.c.request("POST", "/plans/new", {"plan_code": code, "plan_name": f"Smoke Test Monthly {self.tag}",
                                                  "duration_months": "1", "price": "1500", "access_type": "Full Access",
                                                  "description": "Created by smoke_test.py", "benefits": "Smoke test", "status": "active"})
        page = self.c.request("GET", "/plans/")
        self.ids["plan"] = row_id(page.text, code, r"/plans/(\d+)")
        self.record(3, "Plan registration", r.status == 302 and self.ids["plan"] is not None,
                    f"plan {code} saved (1,500 for 1 month)" if self.ids["plan"] else messages(r) or f"status {r.status}")
        return self.ids["plan"] is not None

    def step4_membership(self):
        from datetime import date
        r = self.c.request("POST", "/memberships/register", {"member_id": self.ids["member"], "plan_id": self.ids["plan"],
                                                              "start_date": date.today().isoformat()})
        page = self.c.request("GET", "/memberships/")
        self.ids["ms"] = row_id(page.text, f"Test{self.tag}", r"/payments/new/(\d+)")
        self.record(4, "Membership registration", r.status == 302 and self.ids["ms"] is not None,
                    "membership saved as pending (unpaid)" if self.ids["ms"] else messages(r) or f"status {r.status}")
        return self.ids["ms"] is not None

    def step5_payment(self):
        r = self.c.request("POST", f"/payments/new/{self.ids['ms']}", {"discount_type": "percent", "discount": "10", "charges": "100",
                                                                       "method_id": "1", "amount_paid": "1450"}, follow=True)
        ok = "Payment recorded" in messages(r) and "1,450.00" in r.text
        page = self.c.request("GET", "/memberships/")
        active = ok and row_has(page.text, f"Test{self.tag}", "Active")
        self.record(5, "Payment (1,500 - 10% + 100 = 1,450) and activation", ok and active,
                    "payment recorded, membership Active" if ok and active else messages(r) or "payment not shown")
        return ok

    def step6_attendance(self):
        r = self.c.request("POST", f"/attendance/check-in/{self.ids['member']}")
        m = re.search(r"/attendance/success/(\d+)", r.location or "")
        again = self.c.request("POST", f"/attendance/check-in/{self.ids['member']}", follow=True)
        refused = "Already Checked In" in again.text
        out = self.c.request("POST", f"/attendance/check-out/{m.group(1)}") if m else None
        done = bool(out) and "/attendance/summary/" in (out.location or "")
        hist = self.c.request("GET", f"/attendance/history/{self.ids['member']}")
        ok = bool(m) and refused and done and f"Test{self.tag}" in hist.text
        self.record(6, "Attendance (check-in, duplicate refused, check-out, history)", ok,
                    "visit recorded and closed" if ok else f"check-in={bool(m)} duplicate-refused={refused} check-out={done}")

    def step7_expiration(self):
        r = self.c.request("GET", "/expiration/?filter=active")
        ok = r.status == 200 and f"Test{self.tag}" in r.text
        self.record(7, "Expiration monitoring lists the new membership", ok, "membership found in the expiration monitor" if ok else "not found")

    def step8_renewal(self):
        r = self.c.request("GET", f"/renewals/{self.ids['member']}", follow=False)
        if r.status == 200:                               # eligible: renew for real
            done = self.c.request("POST", f"/renewals/{self.ids['member']}", {"plan_id": str(self.ids["plan"])}, follow=True)
            ok = "Membership renewed" in messages(done) and "until the first payment" in messages(done)
            self.record(8, "Renewal", ok, "renewal saved as pending, waiting for its first payment" if ok else messages(done))
        else:                                             # not eligible yet: the rule must explain why
            why = self.c.request("GET", f"/renewals/{self.ids['member']}", follow=True)
            ok = "Renewal opens 30 days before it ends" in why.text
            self.record(8, "Renewal", ok, "renewal correctly refused: more than 30 days left" if ok else messages(why))

    def step9_reports(self):
        bad = []
        for path in ("/reports/members", "/reports/memberships", "/reports/attendance", "/reports/revenue"):
            r = self.c.request("GET", path)
            if r.status != 200:
                bad.append(path)
        members = self.c.request("GET", "/reports/members")
        found = self.ids.get("number") and self.ids["number"] in members.text
        self.record(9, "Reports (member, membership, attendance, revenue)", not bad and found,
                    "4 reports open; the new member is in the member report" if not bad and found else f"failed: {bad}; member in report: {bool(found)}")

    def step10_dashboard(self):
        r = self.c.request("GET", "/")
        ok = r.status == 200 and "Total Members" in r.text
        self.record(11, "Dashboard shows the key figures", ok, "dashboard opened with its figures" if ok else f"status {r.status}")

    def step11_logout(self):
        self.c.request("POST", "/logout", follow=True)
        after = self.c.request("GET", "/members/")
        ok = after.status == 302 and "/login" in (after.location or "")
        self.record(12, "Logout (pages are closed again)", ok, "after logout the members page redirects to login" if ok else f"status {after.status}")

    def run(self):
        started = time.perf_counter()
        self.step0_health()
        if self.step1_login():
            self.step_pages()
            if self.full:
                for step in (self.step2_member, self.step3_plan, self.step4_membership, self.step5_payment):
                    if step() is False:
                        break
                else:
                    if self.adjust:
                        self.adjust(self.ids["ms"])          # local mode only: make the membership renewable
                    self.step6_attendance()
                    self.step7_expiration()
                    self.step8_renewal()
                    self.step9_reports()
                    self.step10_dashboard()
            else:
                self.step_readonly_extras()
            self.step11_logout()
        self.results.sort(key=lambda r: r["n"])
        return {"ok": bool(self.results) and all(r["ok"] for r in self.results), "results": self.results,
                "seconds": time.perf_counter() - started}

    def step_readonly_extras(self):
        r = self.c.request("GET", "/")
        self.record(11, "Dashboard shows the key figures", r.status == 200 and "Total Members" in r.text,
                    "dashboard opened with its figures" if r.status == 200 else f"status {r.status}")


# ------------------------------------------------------------------------------------------------
def local_app():
    """The app on a temporary copy of the real database (or a fresh one), never on the real file."""
    if "app" not in sys.modules:
        import config
        tmp = tempfile.mkdtemp(prefix="gym_smoke_")
        if os.path.exists(config.DATABASE):
            shutil.copy(config.DATABASE, os.path.join(tmp, "gym.db"))
        config.DATABASE = os.path.join(tmp, "gym.db")
        config.BACKUP_DIR, config.LOG_DIR = os.path.join(tmp, "backups"), os.path.join(tmp, "logs")
    from app import app
    return app


def make_renewable(app):
    def adjust(ms_id):
        from datetime import date, timedelta
        from database.db import get_db
        conn = get_db()
        conn.execute("UPDATE memberships SET start_date = ?, end_date = ? WHERE membership_id = ?",
                     ((date.today() - timedelta(days=25)).isoformat(), (date.today() + timedelta(days=5)).isoformat(), ms_id))
        conn.commit()
        conn.close()
    return adjust


def markdown(target, outcome):
    lines = [f"# Deployment Test Result", "",
             f"- Target: {target}", f"- Run: {datetime.now():%Y-%m-%d %H:%M}",
             f"- Result: {'ALL PASSED' if outcome['ok'] else 'FAILED'} ({sum(r['ok'] for r in outcome['results'])}/{len(outcome['results'])} checks, "
             f"{outcome['seconds']:.1f} s)", "", "| # | Check | Result | Detail |", "|---|---|---|---|"]
    for r in outcome["results"]:
        lines.append(f"| {r['n']} | {r['name']} | {'PASS' if r['ok'] else 'FAIL'} | {r['detail']} |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Lab 45 deployment test")
    ap.add_argument("--url", help="address of the running system, e.g. https://your-app.onrender.com")
    ap.add_argument("--full", action="store_true", help="with --url: also create one Smoke Test member, plan, payment and visit")
    ap.add_argument("--user", default="admin", help="login name (default admin)")
    ap.add_argument("--report", help="save the results to this .md file")
    args = ap.parse_args(argv)

    if args.url:
        password = os.environ.get("SMOKE_PASSWORD") or getpass.getpass(f"Password for {args.user} on {args.url}: ")
        if args.full and input("This creates 1 'Smoke Test' member, plan, membership, payment and visit on the running "
                               "system. Type YES to continue: ").strip() != "YES":
            print("Cancelled.")
            return 1
        client, adjust, target = RemoteClient(args.url), None, args.url
        full = args.full
    else:
        app = local_app()
        password = os.environ.get("SMOKE_PASSWORD") or ("admin123" if os.environ.get("GYM_ENV", "development") != "production" else "")
        if not password:
            password = getpass.getpass(f"Password for {args.user}: ")
        client, adjust, target = LocalClient(app), make_renewable(app), "this computer, temporary copy of the database"
        full = True

    outcome = Smoke(client, args.user, password, full, adjust).run()
    for r in outcome["results"]:
        print(f"{r['n']:>2}  {'PASS' if r['ok'] else 'FAIL'}  {r['name']}: {r['detail']}")
    print("\nALL CHECKS PASSED." if outcome["ok"] else "\nSOME CHECKS FAILED.")
    if args.report:
        with open(args.report, "w", encoding="utf-8") as f:
            f.write(markdown(target, outcome))
        print("Saved", args.report)
    return 0 if outcome["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
