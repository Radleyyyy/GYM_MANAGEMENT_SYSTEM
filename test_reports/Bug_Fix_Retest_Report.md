# Gym Management System - Bug Fix Retest Report

- **Date:** November 30, 2026 08:13 PM
- **Environment:** Python 3.13.18 on Linux, SQLite (temporary test database)
- **Scope:** Every bug fixed in Lab 43 is retested, and the Bug Tracker pages are checked.

## Summary

| Total tests | Passed | Failed | Errors | Pass rate | Time |
|---|---|---|---|---|---|
| 28 | 28 | 0 | 0 | 100% | 0.9 s |

## Results by area

| Area | Tests | Passed | Result |
|---|---|---|---|
| B005 Memberships (Critical): an unpaid pending membership cannot be activated by hand | 4 | 4 | PASS |
| B006 Attendance (High): a forgotten check-out no longer blocks the next visit | 5 | 5 | PASS |
| B007 Notifications (Medium): members who already renewed get no renewal reminders | 4 | 4 | PASS |
| B008 Reports (Medium): dates follow the local clock, not SQLite's UTC clock | 3 | 3 | PASS |
| B001-B004 (found in Lab 42): the earlier fixes still hold | 4 | 4 | PASS |
| Bug Tracker: record, filter and update bugs (Administrator and Gym Manager only) | 8 | 8 | PASS |

## B005 Memberships (Critical): an unpaid pending membership cannot be activated by hand

| # | Test case | What it checks | Result |
|---|---|---|---|
| 1 | `test_activate_button_is_not_offered` | The Memberships page shows no Activate button for a pending membership | PASS |
| 2 | `test_activate_button_is_refused_and_member_stays_out` | Posting 'active' for an unpaid pending membership changes nothing and check-in stays denied | PASS |
| 3 | `test_first_payment_still_activates` | The correct route still works: the first payment activates the membership and the member can check in | PASS |
| 4 | `test_pending_can_still_be_cancelled` | A pending membership can still be cancelled | PASS |

## B006 Attendance (High): a forgotten check-out no longer blocks the next visit

| # | Test case | What it checks | Result |
|---|---|---|---|
| 1 | `test_check_out_page_does_not_list_forgotten_visits` | The check-out list shows only real, current visits | PASS |
| 2 | `test_dashboard_does_not_count_forgotten_visits` | 'Inside now' on the dashboard ignores visits left open for more than 12 hours | PASS |
| 3 | `test_history_shows_not_recorded_and_averages_ignore_it` | The history page says 'Not recorded' and the average duration is not distorted | PASS |
| 4 | `test_old_open_visit_is_closed_and_member_can_check_in` | A visit open for 14 hours is closed (duration unknown) and the member may check in again | PASS |
| 5 | `test_recent_open_visit_is_kept` | A visit open for 2 hours is a real visit: check-in is still refused as Already Checked In | PASS |

## B007 Notifications (Medium): members who already renewed get no renewal reminders

| # | Test case | What it checks | Result |
|---|---|---|---|
| 1 | `test_active_member_near_expiry_still_gets_reminder` | No over-correction: an active membership ending in 1 day with no renewal still gets its reminder | PASS |
| 2 | `test_member_who_did_not_renew_is_still_told` | No over-correction: an expired membership with nothing newer still produces the expired notice | PASS |
| 3 | `test_old_expired_membership_gives_no_expired_notice` | A member with a current membership gets no 'has expired' notice for an old one | PASS |
| 4 | `test_renewal_stops_reminders_and_clears_unread_ones` | A 7-day reminder is created, then the member renews: the reminder is marked read and none is added | PASS |

## B008 Reports (Medium): dates follow the local clock, not SQLite's UTC clock

| # | Test case | What it checks | Result |
|---|---|---|---|
| 1 | `test_membership_created_at_6am_manila_counts_on_that_day` | A membership stored as 22:00 UTC on 30 Nov (6 AM on 1 Dec in Manila) is a 1 Dec membership | PASS |
| 2 | `test_new_member_gets_the_local_registration_date` | create_member stores Python's local date (SQLite's own default is the UTC date) | PASS |
| 3 | `test_notification_time_is_shown_in_local_time` | The Notifications page shows 04:00 (Manila) for a notice stored as 20:00 UTC | PASS |

## B001-B004 (found in Lab 42): the earlier fixes still hold

| # | Test case | What it checks | Result |
|---|---|---|---|
| 1 | `test_b001_mobile_viewport` | B001: every page declares a mobile viewport | PASS |
| 2 | `test_b002_leftover_test_page_is_gone` | B002: /db-test does not exist | PASS |
| 3 | `test_b003_cross_site_post_is_refused` | B003: a POST that comes from another website is refused | PASS |
| 4 | `test_b004_browser_protection_headers` | B004: security headers are sent and private pages are not cached | PASS |

## Bug Tracker: record, filter and update bugs (Administrator and Gym Manager only)

| # | Test case | What it checks | Result |
|---|---|---|---|
| 1 | `test_bad_input_is_safe` | Unknown bug numbers redirect; HTML in a problem is shown as text | PASS |
| 2 | `test_known_bugs_are_recorded` | B001-B009 are in the tracker; B001-B008 are Resolved with a Passed retest and B009 is Open | PASS |
| 3 | `test_list_page_and_filters` | The page lists bugs; the status and severity filters narrow them | PASS |
| 4 | `test_only_manager_roles_can_open_the_tracker` | Administrator and Gym Manager can open it; Receptionist, Cashier, Trainer and Report Officer get 403 | PASS |
| 5 | `test_report_a_bug_gets_the_next_code` | A new bug gets the next Bxxx number and starts as Open | PASS |
| 6 | `test_resolved_needs_resolution_and_passed_retest` | Resolved is refused without a resolution or without a Passed retest | PASS |
| 7 | `test_seeding_twice_adds_nothing` | Starting the app again does not duplicate or overwrite bugs | PASS |
| 8 | `test_update_a_bug_through_the_six_activities` | A bug goes from Open to Resolved with root cause, resolution and a Passed retest | PASS |

## Problems found

None. Every test passed.

## Conclusion

All tests passed. The tested functions behave as specified.
