# Gym Management System - Bug Tracking and System Refinement Report

**Definition.** A *bug* is a behaviour that differs from what the system is supposed to do. *Bug tracking* is the written record of each bug from the moment it is found until it is fixed and retested. *Refinement* is the improvement of the system that results.

| Item | Value |
|---|---|
| System | Gym Management System (Python Flask + SQLite) |
| Stage | Lab 43 - Bug Tracking and System Refinement |
| Prepared by | Radley, IM101 Advanced Database Systems, Saint Mary's University |
| Live tracker | Run the app, log in as `admin` or `manager`, click **Bug Tracker** in the menu (`/bugs/`) |
| Retest evidence | `python -m tests.report bugs` creates `test_reports/Bug_Fix_Retest_Report.md` (28 tests, all passed) |

## 1. Bug tracking table

| Bug ID | Module | Problem | Severity | Resolution | Status |
|---|---|---|---|---|---|
| B001 | Interface | Pages had no mobile viewport setting | Low | Added viewport meta tag in `templates/base.html` | Resolved |
| B002 | Security | Leftover `/db-test` page reachable | Medium | Removed from `controllers/main.py` | Resolved |
| B003 | Security | No protection against cross-site form posts (CSRF) | High | Cross-site POST refused (403) in `app.py` | Resolved |
| B004 | Security | No browser protection headers; pages cached after logout | Medium | Added headers and `Cache-Control: no-store` in `app.py` | Resolved |
| B005 | Memberships | Unpaid pending membership could be activated by hand; member then checks in free | **Critical** | Pending can only be cancelled; activation only by first payment | Resolved |
| B006 | Attendance | Forgotten check-out blocked the next visit and inflated "inside now" | High | Visits open over 12 hours are closed automatically | Resolved |
| B007 | Notifications | Renewed members still got "please renew" and "has expired" notices | Medium | Renewed memberships are skipped; their unread reminders are marked read | Resolved |
| B008 | Reports | Records made before 8 AM (Philippine time) counted on the previous day | Medium | Reports, dashboard and notification times use local time | Resolved |
| B009 | Memberships | New membership ends on the same day of the next month, a renewal ends one day earlier | Low | Not changed: needs a decision (see section 4) | **Open** |

B001-B004 came from Lab 42 (UAT-01 to UAT-04 in `docs/UAT_Acceptance_Report.md`). B005-B009 were found in this lab by reading the code and reproducing suspected problems.

## 2. The six activities, applied

### B005 - Unpaid membership activated by hand (Critical)
1. **Identify.** The Memberships page offered *Activate* for a pending membership with no payment.
2. **Reproduce.** Register a membership (pending, unpaid) -> Memberships -> *Activate* -> Attendance -> check-in is allowed.
3. **Root cause.** `STATUS_RULES` (Lab 11) allowed `pending -> active`. Lab 34 later made the first payment the trigger, but the manual path stayed open.
4. **Modify code.** `models/membership_model.py`: `pending` may only go to `cancelled`; `change_status` refuses `pending -> active` with a clear message.
5. **Retest.** `TestB005ManualActivation` (4 tests): the request is refused, check-in stays denied (*Payment Required*), no Activate button, the first payment still activates, cancelling still works.
6. **Document.** This report and bug B005 in the tracker.

### B006 - Forgotten check-out (High)
1. **Identify.** A member who forgot to check out the day before saw *Access Denied - Already Checked In* and was counted as inside.
2. **Reproduce.** Check a member in, do not check out, try again the next day (or insert a visit 14 hours old).
3. **Root cause.** The database allows one open visit per member (`ux_one_open_visit`) and nothing ever closed a forgotten visit.
4. **Modify code.** `attendance_model.close_stale_visits()` closes a visit open for more than 12 hours (check-out = check-in time, duration left empty so averages are not distorted). It runs before every page (`app.py`) and inside `is_inside`, `list_open_visits` and `dashboard_data`. The history page shows *Not recorded*.
5. **Retest.** `TestB006ForgottenCheckout` (5 tests), including: a 2-hour visit is kept, a 14-hour visit is closed, the dashboard and check-out list ignore it, the average ignores it.
6. **Document.** This report and bug B006 in the tracker.

### B007 - Reminders for members who already renewed (Medium)
1. **Identify.** Notifications asked renewed members to renew.
2. **Reproduce.** Renew a membership that ends in 5 days -> Notifications still shows a 7-day reminder for the old membership. A member with an old expired and a current active membership got an "expired" notice.
3. **Root cause.** `generate_notifications` used every active, pending and expired membership without checking for a newer one.
4. **Modify code.** `models/notification_model.py`: skip a membership when the same member has another active or pending membership that ends later, and mark its unread reminders as read.
5. **Retest.** `TestB007RenewedReminders` (4 tests), including two guards that members who did *not* renew are still notified.
6. **Document.** This report and bug B007 in the tracker.

### B008 - Dates one day behind before 8 AM (Medium)
1. **Identify.** Anything created between midnight and 8 AM Philippine time was dated the day before.
2. **Reproduce.** A membership saved at 22:00 UTC on 30 Nov (6 AM on 1 Dec in Manila) appeared in the 30 Nov report.
3. **Root cause.** SQLite stores `CURRENT_TIMESTAMP` and `date('now')` in UTC, 8 hours behind the Philippines.
4. **Modify code.** `report_model.py` and `dashboard_model.py` read `created_at` with `'localtime'`; `notification_model.py` shows notice times in local time; `member_model.create_member` saves Python's local date as the registration date.
5. **Retest.** `TestB008LocalDates` (3 tests, run with the Asia/Manila time zone).
6. **Document.** This report and bug B008 in the tracker.

## 3. Scenarios from the lab sheet - checked, no bug found

The four example bugs in the lab sheet were reproduced against the current code. Each is already prevented, so none was added to the tracker.

| Lab sheet example | Result | Existing test |
|---|---|---|
| Wrong expiration date (membership) | `create_membership` refuses an end date that does not match the plan | `test_wrong_end_date_refused` |
| Expired member allowed (attendance) | Check-in denied: *Membership Expired* | `test_expired_membership_cannot_check_in` |
| Incorrect balance (payment) | Balance is exact decimal arithmetic; overpayment refused | `test_overpaying_the_remaining_balance_rejected`, UAT accuracy tests |
| Wrong renewal period (renewal) | New period starts the day after the old one ends | `test_period_after_current_membership`, `test_period_for_lapsed_membership` |

## 4. Open item for the instructor or gym manager

**B009 (Low).** A new membership of 1 month starting 1 Jan ends 1 Feb (32 days counting both days). A renewal of 1 month starting 2 Feb ends 1 Mar (28 days). Both rules are tested and consistent inside themselves, but they differ. Changing either rule moves every expiration date, so it was left alone. Decision needed: should the end date of a new membership also be one day earlier?

## 5. How to retest by hand

1. `git pull`, then `python app.py`, then log in as `admin` / `admin123`.
2. **B005:** Register a member, register a membership, open **Memberships**: the pending row has only *Pay* and *Cancel* (no *Activate*).
3. **B007:** Open **Notifications**, then **Renewals**, renew a member whose membership ends within 30 days, return to **Notifications**: that member's reminder is marked read.
4. **Bug Tracker:** Click **Bug Tracker**, filter by status *Open* (B009), click **Report a Bug**, then **Update** it through to Resolved.

## 6. Conclusion

Four real defects (one Critical, one High, two Medium) were found, reproduced, traced to a root cause, fixed and retested; each retest fails on the old code and passes on the new code. All 247 automated tests pass. One Low item (B009) stays open pending a decision. The system is stable for the next stage, backup and recovery (Lab 44).
