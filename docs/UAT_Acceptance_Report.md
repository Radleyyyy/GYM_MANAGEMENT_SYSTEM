# Gym Management System - UAT Acceptance Report

**Definition.** An acceptance report is the summary that decides whether the users accept the system for use. It combines the testers' results with the automated evidence.

| Item | Value |
|---|---|
| System | Gym Management System (Python Flask + SQLite) |
| Stage | Lab 42 - User Acceptance Testing |
| Prepared by | Radley, IM101 Advanced Database Systems, Saint Mary's University |
| Test period | ____________ to ____________ |

## 1. Scope and method
1. **Automated evidence (done).** `python -m tests.report uat` runs 42 checks on speed, security, reliability, accuracy and interface. Full results: `test_reports/UAT_Automated_Evidence_Report.md`. All 42 passed on the build below.
2. **User testing (to be done by real users).** Staff follow `docs/UAT_Checklist.md` and fill in `docs/UAT_User_Feedback_Form.md`. The results are entered in section 3 and 4 of this report.

## 2. Automated evidence summary
| Criterion | Evidence | Result |
|---|---|---|
| Functionality | All 26 pages open; the 13-step end-to-end scenario (Lab 41) passes | Pass |
| Usability | Every page has a title, language and phone viewport; form fields have labels; destructive buttons ask first; friendly 403/404 pages | Pass |
| Accuracy: payments | 500 random bills equal exact arithmetic; part-payments end at balance 0.00 and status *paid*; overpayment refused | Pass |
| Accuracy: attendance | 5 check-in situations decided correctly; two simultaneous check-ins give one visit | Pass |
| Accuracy: expiration | 10,000 end dates match a calendar walk; the four filters equal a brute-force check; daily job expires only the right memberships | Pass |
| Reports | Revenue, visit and average totals equal independent calculations | Pass |
| Performance | With 300 members and 3,000 visits, every page and report answers in well under 2 s (largest measured: 29 ms) | Pass |
| Reliability | Two simultaneous full payments give one payment; failed payments save nothing; bad URLs and bad form data never give a server error | Pass |
| Security | 58 of 58 protected routes redirect anonymous users; passwords hashed; HttpOnly + SameSite cookie; role limits enforced; SQL injection and HTML injection harmless; cross-site POST refused; open redirect blocked | Pass |
| Interface design | Consistent layout; menu shows only allowed modules | Pass (users to confirm) |

## 3. User results (fill in after testing)
| Criterion | Testers | Checklist items passed | Average rating (1-5) | Accepted? |
|---|---|---|---|---|
| Functionality | | / 7 | | ☐ Yes ☐ No |
| Usability | | / 4 | | ☐ Yes ☐ No |
| Accuracy (payments, attendance, expiration) | | / 11 | | ☐ Yes ☐ No |
| Reports | | / 3 | | ☐ Yes ☐ No |
| Performance | | / 2 | | ☐ Yes ☐ No |
| Reliability | | / 3 | | ☐ Yes ☐ No |
| Security | | / 5 | | ☐ Yes ☐ No |
| Interface design | | / 3 | | ☐ Yes ☐ No |

**User comments and requests:** ______________________________________________

## 4. Defects found during UAT preparation
These were found while preparing the acceptance tests and fixed in this lab. They are carried to Lab 43 (Bug Tracking).

| ID | Problem | Fix |
|---|---|---|
| UAT-01 | Pages had no mobile viewport setting, so they were tiny on a phone. | Added `<meta name="viewport">` in `templates/base.html`. |
| UAT-02 | A leftover test page `/db-test` was reachable and left a database connection open. | Removed from `controllers/main.py`. |
| UAT-03 | A form on another website could submit actions for a logged-in user (no CSRF protection). | Cross-site POST refused (403) in `app.py`. |
| UAT-04 | No browser protection headers; private pages could be shown again from the cache after logout. | Added `X-Frame-Options`, `X-Content-Type-Options`, `Referrer-Policy`, `Cache-Control: no-store` in `app.py`. |

## 5. Decision and sign-off
☐ Accepted  ☐ Accepted with conditions: ____________________  ☐ Rejected

| Role | Name | Signature | Date |
|---|---|---|---|
| Gym Manager | | | |
| Receptionist | | | |
| Cashier | | | |
| Developer | Radley | | |
