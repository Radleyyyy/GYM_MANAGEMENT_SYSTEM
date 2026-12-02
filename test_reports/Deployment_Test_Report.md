# Gym Management System - Deployment Test Report

- **Date:** December 02, 2026 01:58 PM
- **Environment:** Python 3.13.18 on Linux, SQLite (temporary test database)
- **Scope:** User management, production mode, health check, the deployment test and the Lab 45 documents.

## Summary

| Total tests | Passed | Failed | Errors | Pass rate | Time |
|---|---|---|---|---|---|
| 28 | 28 | 0 | 0 | 100% | 6.5 s |

## Results by area

| Area | Tests | Passed | Result |
|---|---|---|---|
| User accounts: add, edit, reset passwords, change your own password | 9 | 9 | PASS |
| Health check: the hosting service can see that the system and database work | 2 | 2 | PASS |
| Production mode: unsafe settings stop the system from starting; safe ones give a clean, locked-down system | 7 | 7 | PASS |
| The deployment test (smoke_test.py) that you run against the deployed system | 4 | 4 | PASS |
| Deliverables: every part of Lab 45 has its document, with the sections the lab sheet asks for | 6 | 6 | PASS |

## User accounts: add, edit, reset passwords, change your own password

| # | Test case | What it checks | Result |
|---|---|---|---|
| 1 | `test_change_own_password` | Every role can open the page; wrong current, same, weak and mismatched passwords are refused; a good change works | PASS |
| 2 | `test_edit_role_and_deactivate` | Changing a role changes access; an inactive account cannot log in | PASS |
| 3 | `test_list_never_shows_password_hashes` | The user list shows accounts but no password data | PASS |
| 4 | `test_new_user_can_log_in_and_gets_only_their_role` | A new Cashier logs in, opens payments, and is refused the member list | PASS |
| 5 | `test_new_user_validation` | Weak or mismatched passwords, bad usernames, bad roles and duplicate usernames are refused | PASS |
| 6 | `test_only_the_administrator_manages_users` | Administrator 200; every other role gets 403 on the user pages | PASS |
| 7 | `test_password_rules` | password_problem accepts a good password and explains each bad one | PASS |
| 8 | `test_reset_password` | The old password stops working, the new one works, and a lock-out is cleared | PASS |
| 9 | `test_the_last_administrator_is_protected` | You cannot deactivate yourself, or demote or deactivate the last active Administrator | PASS |

## Health check: the hosting service can see that the system and database work

| # | Test case | What it checks | Result |
|---|---|---|---|
| 1 | `test_health_is_public_and_shows_only_the_status` | /health answers without a login and reveals nothing else | PASS |
| 2 | `test_health_reports_a_broken_database` | If the database cannot be opened, /health answers 503, not 200 | PASS |

## Production mode: unsafe settings stop the system from starting; safe ones give a clean, locked-down system

| # | Test case | What it checks | Result |
|---|---|---|---|
| 1 | `test_clean_locked_down_production_start` | Good settings: only the admin account, no demo members, plans kept, secure cookie, no debug, default password rejected | PASS |
| 2 | `test_deployment_check_fails_on_unsafe_production` | deploy_check.py reports FAIL when a development database (demo accounts) is used in production mode | PASS |
| 3 | `test_deployment_check_passes_in_production` | deploy_check.py reports no failure for a correct production setup | PASS |
| 4 | `test_development_start_keeps_the_demo_data` | Without GYM_ENV the system behaves as before: demo accounts and demo members exist | PASS |
| 5 | `test_refuses_the_default_or_short_secret_key` | The default 'change-this-later' and short keys are refused | PASS |
| 6 | `test_refuses_to_create_the_first_admin_without_a_good_password` | A new production database needs ADMIN_PASSWORD, and it may not be a weak one | PASS |
| 7 | `test_refuses_to_start_without_a_secret_key` | GYM_ENV=production without SECRET_KEY: the system stops with a clear message | PASS |

## The deployment test (smoke_test.py) that you run against the deployed system

| # | Test case | What it checks | Result |
|---|---|---|---|
| 1 | `test_a_broken_page_is_caught` | If a main page fails, the test reports FAIL instead of passing | PASS |
| 2 | `test_full_test_passes_all_checks` | Login, member, plan, membership, payment, attendance, expiration, renewal, reports, dashboard and logout all pass | PASS |
| 3 | `test_read_only_test_creates_no_data` | Without --full nothing is written: member, plan and payment counts stay the same | PASS |
| 4 | `test_wrong_password_is_reported` | A wrong password makes the login check fail and stops the test | PASS |

## Deliverables: every part of Lab 45 has its document, with the sections the lab sheet asks for

| # | Test case | What it checks | Result |
|---|---|---|---|
| 1 | `test_demonstration_guide_follows_the_flow` | The 15 steps of the final demonstration, in order | PASS |
| 2 | `test_deployment_checklist_covers_part_a` | Production database, configuration, accounts, security, backup, libraries, assets and the checklist itself | PASS |
| 3 | `test_deployment_test_report_covers_part_b` | The ten deployment tests are all in the report | PASS |
| 4 | `test_readme_explains_setup_and_deployment` | README has setup, run, test and deploy instructions | PASS |
| 5 | `test_requirements_list_the_libraries` | requirements.txt names Flask and gunicorn | PASS |
| 6 | `test_user_manual_has_the_fourteen_sections_in_order` | User Manual sections 1-14 of Part C, in order | PASS |

## Problems found

None. Every test passed.

## Conclusion

All tests passed. The tested functions behave as specified.
