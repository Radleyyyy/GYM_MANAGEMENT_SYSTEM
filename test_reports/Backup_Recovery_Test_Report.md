# Gym Management System - Backup and Recovery Test Report

- **Date:** December 01, 2026 11:19 AM
- **Environment:** Python 3.13.18 on Linux, SQLite (temporary test database)
- **Scope:** Backup, simulated data loss, restore and verification (Lab 44), including the 12-step recovery drill.

## Summary

| Total tests | Passed | Failed | Errors | Pass rate | Time |
|---|---|---|---|---|---|
| 19 | 19 | 0 | 0 | 100% | 0.8 s |

## Results by area

| Area | Tests | Passed | Result |
|---|---|---|---|
| Backup: a complete, checked copy of the database | 4 | 4 | PASS |
| Recovery: data loss, restore and verification | 6 | 6 | PASS |
| Recovery drill: the 12 lab activities on a temporary copy | 3 | 3 | PASS |
| Backup & Recovery pages: Administrator only, with a typed confirmation to restore | 6 | 6 | PASS |

## Backup: a complete, checked copy of the database

| # | Test case | What it checks | Result |
|---|---|---|---|
| 1 | `test_backup_is_a_complete_valid_copy` | The backup file passes the check and holds the same number of rows as the live database | PASS |
| 2 | `test_backup_is_a_separate_file` | Changing the live database afterwards does not change the backup | PASS |
| 3 | `test_list_shows_newest_first_with_counts` | The list shows each backup with its row counts | PASS |
| 4 | `test_two_backups_in_the_same_second_get_different_names` | Creating backups quickly never overwrites an earlier one | PASS |

## Recovery: data loss, restore and verification

| # | Test case | What it checks | Result |
|---|---|---|---|
| 1 | `test_damaged_backup_is_refused_and_data_is_kept` | A corrupt file is shown as Damaged and cannot be restored; live data is untouched | PASS |
| 2 | `test_database_without_gym_tables_is_refused` | A healthy SQLite file that is not a gym database cannot be restored | PASS |
| 3 | `test_deleted_data_comes_back_after_restore` | Delete members, restore the backup: every member is back and rows are identical | PASS |
| 4 | `test_only_backup_file_names_are_accepted` | Folders, '..' and other file names are rejected | PASS |
| 5 | `test_restore_saves_the_current_data_first` | A 'before restore' backup holds the data that the restore replaced | PASS |
| 6 | `test_users_and_plans_survive_a_restore` | Logins and plans come back too (the whole database is restored) | PASS |

## Recovery drill: the 12 lab activities on a temporary copy

| # | Test case | What it checks | Result |
|---|---|---|---|
| 1 | `test_all_twelve_activities_pass` | Every activity of Lab 44 passes and each verify step compares real checksums | PASS |
| 2 | `test_drill_detects_a_restore_that_loses_data` | If the restore step did not bring the data back, verification reports a mismatch | PASS |
| 3 | `test_drill_leaves_the_real_database_unchanged` | The drill never writes to the live database | PASS |

## Backup & Recovery pages: Administrator only, with a typed confirmation to restore

| # | Test case | What it checks | Result |
|---|---|---|---|
| 1 | `test_create_backup_from_the_page` | The button creates a file and the list shows it | PASS |
| 2 | `test_download_gives_a_sqlite_file` | Download returns the real database file | PASS |
| 3 | `test_drill_page_shows_the_twelve_steps` | Run Recovery Drill shows 12 PASS rows | PASS |
| 4 | `test_only_the_administrator_can_open_the_pages` | Administrator 200; Gym Manager, Receptionist, Cashier, Trainer, Report Officer 403 | PASS |
| 5 | `test_restore_needs_the_typed_word` | Restore does nothing without RESTORE, and works with it | PASS |
| 6 | `test_unknown_file_names_are_handled` | A made-up name redirects with a message instead of an error page | PASS |

## Problems found

None. Every test passed.

## Conclusion

All tests passed. The tested functions behave as specified.
