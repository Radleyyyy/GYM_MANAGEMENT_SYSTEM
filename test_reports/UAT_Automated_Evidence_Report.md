# Gym Management System - UAT Automated Evidence Report

- **Date:** November 30, 2026 07:53 PM
- **Environment:** Python 3.13.18 on Linux, SQLite (temporary test database)
- **Scope:** Measurable acceptance criteria: performance, security, reliability, accuracy and interface checks.

## Summary

| Total tests | Passed | Failed | Errors | Pass rate | Time |
|---|---|---|---|---|---|
| 42 | 42 | 0 | 0 | 100% | 5.9 s |

## Results by area

| Area | Tests | Passed | Result |
|---|---|---|---|
| Performance: pages stay fast with 300 members, 300 payments and 3,000 visits loaded | 6 | 6 | PASS |
| Security: login, roles, safe input, browser protections | 12 | 12 | PASS |
| Reliability: no double charging, no double check-in, no half-saved data | 6 | 6 | PASS |
| Accuracy: payments, dates, attendance, expiration and report totals match an independent calculation | 10 | 10 | PASS |
| Usability and interface: every page loads, is titled, scales to a phone and links work | 8 | 8 | PASS |

## Performance: pages stay fast with 300 members, 300 payments and 3,000 visits loaded

| # | Test case | What it checks | Result |
|---|---|---|---|
| 1 | `test_bulk_data_loaded` | The bulk dataset is present (300 members, 3,000 visits) | PASS |
| 2 | `test_checkin_and_payment_are_fast` | Checking a member in and recording a payment each take under 1 second | PASS |
| 3 | `test_daily_expiration_job_is_fast` | The daily expiration job processes 300 memberships in under 2 seconds | PASS |
| 4 | `test_main_pages_are_fast` | Every main page answers in under 2 seconds with the bulk data loaded | PASS |
| 5 | `test_many_requests_in_a_row` | 100 page requests in a row all succeed with a steady response time | PASS |
| 6 | `test_reports_are_fast` | All four reports for a full year of data answer in under 2 seconds | PASS |

## Security: login, roles, safe input, browser protections

| # | Test case | What it checks | Result |
|---|---|---|---|
| 1 | `test_anonymous_visitors_cannot_open_any_page` | Every page except the login page redirects an anonymous visitor to the login page | PASS |
| 2 | `test_cross_site_post_is_blocked` | A form posted from another website is refused; the same site is accepted | PASS |
| 3 | `test_html_in_input_is_escaped` | A <script> typed into a name is shown as text, never run | PASS |
| 4 | `test_leftover_test_route_is_gone` | The old /db-test diagnostic page no longer exists | PASS |
| 5 | `test_open_redirect_is_blocked` | The login 'next' address cannot send a user to another website | PASS |
| 6 | `test_passwords_are_hashed` | No password is stored as plain text | PASS |
| 7 | `test_roles_are_enforced` | Each role is refused the modules it should not use (403) | PASS |
| 8 | `test_security_headers` | Pages carry anti-clickjacking, no-sniff and no-cache headers; static files may be cached | PASS |
| 9 | `test_session_cookie_flags` | The session cookie is HttpOnly and SameSite | PASS |
| 10 | `test_sql_injection_is_harmless` | SQL injection text in the login and search boxes does nothing | PASS |
| 11 | `test_state_changes_need_post` | Pages that change data refuse GET requests | PASS |
| 12 | `test_wrong_password_message_is_generic` | A wrong password and an unknown user get the same message (no account guessing) | PASS |

## Reliability: no double charging, no double check-in, no half-saved data

| # | Test case | What it checks | Result |
|---|---|---|---|
| 1 | `test_bad_requests_never_crash` | Odd addresses and odd form data give friendly pages, never a server error | PASS |
| 2 | `test_data_survives_a_restart` | Saved data is still there when the database is opened again | PASS |
| 3 | `test_failed_payment_saves_nothing` | A rejected payment leaves the membership and payment records untouched | PASS |
| 4 | `test_repeated_use_stays_consistent` | 50 members registered one after another all get unique numbers | PASS |
| 5 | `test_two_cashiers_paying_at_once` | Two payments for the same bill sent at the same moment: only one is accepted | PASS |
| 6 | `test_two_desks_checking_in_at_once` | Two check-ins for the same member at the same moment: only one visit is opened | PASS |

## Accuracy: payments, dates, attendance, expiration and report totals match an independent calculation

| # | Test case | What it checks | Result |
|---|---|---|---|
| 1 | `test_bill_matches_exact_arithmetic` | 500 random bills equal the exact (fraction) calculation to the centavo | PASS |
| 2 | `test_checkin_rules_decide_correctly` | Check-in is allowed only for an active, paid, unexpired membership (5 situations) | PASS |
| 3 | `test_checkout_duration_is_exact` | Checking out 90 minutes after check-in records exactly 90 minutes | PASS |
| 4 | `test_daily_job_expires_the_right_memberships` | The daily job expires only lapsed active/pending memberships, and keeps cancelled ones | PASS |
| 5 | `test_durations_are_shown_correctly` | Visit lengths are written in minutes under an hour and in hours (one decimal) after that | PASS |
| 6 | `test_end_dates_match_a_calendar_walk` | Membership end dates for 1 to 24 months over 2,000 start dates match a month-by-month calendar walk | PASS |
| 7 | `test_expiration_lists_match_a_brute_force_check` | The expiration filters list exactly the memberships a plain date comparison finds | PASS |
| 8 | `test_overpayment_is_refused` | Paying more than the balance is refused and nothing is saved | PASS |
| 9 | `test_partial_payments_add_up` | Paying a bill in three parts leaves the right balance each time and ends 'paid' | PASS |
| 10 | `test_report_totals_match_the_records` | Report totals equal independent SQL totals on a known set of payments and visits | PASS |

## Usability and interface: every page loads, is titled, scales to a phone and links work

| # | Test case | What it checks | Result |
|---|---|---|---|
| 1 | `test_destructive_actions_ask_first` | Archive, delete and cancel buttons ask for confirmation | PASS |
| 2 | `test_error_pages_are_friendly` | A missing page and a forbidden page explain the problem and offer a way back | PASS |
| 3 | `test_every_page_opens` | All 26 pages open without an error | PASS |
| 4 | `test_every_sidebar_link_works` | Every link in the menu opens a page for the administrator | PASS |
| 5 | `test_form_fields_have_labels` | Every visible form field on the main forms has a label | PASS |
| 6 | `test_menu_shows_only_allowed_modules` | Each role sees only its own menu entries | PASS |
| 7 | `test_messages_explain_problems` | An empty registration form lists what to fix instead of failing silently | PASS |
| 8 | `test_pages_have_title_language_and_viewport` | Every page has a title, a language and a mobile viewport setting | PASS |

## Measurements

| Criterion | What was measured | Result | Target |
|---|---|---|---|
| Payment accuracy | Random bills checked against exact arithmetic | 500 of 500 exact | all exact |
| Attendance accuracy | Check-in decisions for 5 membership situations | 5 of 5 correct | all correct |
| Expiration accuracy | End-date calculations checked against a calendar walk | 10000 of 10000 correct | all |
| Expiration accuracy | Expiration filters (today, 7 days, 30 days, expired) vs brute force | 4 of 4 identical | all identical |
| Payment accuracy | Three part-payments 300.50 + 400.25 + 299.25 | balance 0.00, status paid | 1,000.00 total |
| Reports | Revenue 600.75 over 3 payments; 3 visits averaging 60 min | matches independent totals | exact |
| Performance | Record a payment | 4 ms | < 1000 ms |
| Performance | Check a member in | 5 ms | < 1000 ms |
| Performance | Daily expiration job (300 memberships) | 3 ms | < 2000 ms |
| Performance | GET / (bulk data) | 18 ms | < 2000 ms |
| Performance | GET /members/ (bulk data) | 19 ms | < 2000 ms |
| Performance | GET /members/?q=Bulk1 (bulk data) | 6 ms | < 2000 ms |
| Performance | GET /memberships/ (bulk data) | 30 ms | < 2000 ms |
| Performance | GET /billing/ (bulk data) | 16 ms | < 2000 ms |
| Performance | GET /payments/ (bulk data) | 12 ms | < 2000 ms |
| Performance | GET /plans/ (bulk data) | 9 ms | < 2000 ms |
| Performance | GET /courses/ (bulk data) | 5 ms | < 2000 ms |
| Performance | GET /attendance/monitor (bulk data) | 7 ms | < 2000 ms |
| Performance | GET /attendance/history/5 (bulk data) | 5 ms | < 2000 ms |
| Performance | GET /expiration/ (bulk data) | 16 ms | < 2000 ms |
| Performance | GET /notifications/ (bulk data) | 16 ms | < 2000 ms |
| Performance | 100 requests to the member list | avg 13 ms, max 23 ms | max < 2000 ms |
| Performance | Report: members (one year, 3,000 visits) | 7 ms | < 2000 ms |
| Performance | Report: memberships (one year, 3,000 visits) | 12 ms | < 2000 ms |
| Performance | Report: attendance (one year, 3,000 visits) | 20 ms | < 2000 ms |
| Performance | Report: revenue (one year, 3,000 visits) | 23 ms | < 2000 ms |
| Reliability | 50 registrations in a row | 50 unique numbers | 50 |
| Reliability | Two simultaneous full payments for one bill | 1 saved | exactly 1 |
| Reliability | Two simultaneous check-ins for one member | 1 open visit | exactly 1 |
| Security | Anonymous requests to protected routes redirected to login | 58 of 58 | all |
| Security | Accounts with a hashed password | 6 of 6 | all |
| Security | Role restrictions checked | 10 of 10 refused | all refused |
| Functionality | Pages opened by the administrator | 26 of 26 | all open |

## Problems found

None. Every test passed.

## Conclusion

All tests passed. The tested functions behave as specified.
