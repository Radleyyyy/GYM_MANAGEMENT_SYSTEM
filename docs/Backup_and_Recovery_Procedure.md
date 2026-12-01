# Gym Management System - Database Backup and Recovery Procedure (Lab 44)

**Definition.** A *backup* is a complete copy of the database saved in a separate file. *Recovery* (or *restore*) is copying a backup back so the system returns to the state it had when the backup was made.

| Item | Value |
|---|---|
| Database | `database/gym.db` (SQLite) |
| Backup folder | `backups/` in the project folder (not uploaded to GitHub) |
| Backup page | Log in as `admin`, click **Backup & Recovery** (`/backup/`). Administrator only |
| Terminal tool | `backup_db.py` (works even when the website will not start) |
| Evidence | `python -m tests.report backup` creates `test_reports/Backup_Recovery_Test_Report.md` (19 tests, all passed) |

## 1. How backups are made

- The copy uses SQLite's own backup function, so it is consistent even while the system is running (no half-written data).
- Each backup is checked before it is kept: the file must pass SQLite's integrity check, contain the gym tables and have no broken links between records. A bad copy is deleted, never kept.
- File names: `gym_backup_YYYYMMDD_HHMMSS.db` (made by you) and `gym_prerestore_YYYYMMDD_HHMMSS.db` (made automatically just before every restore).
- The backup holds the whole database: members, memberships, payments, attendance, expiration records, notifications, plans, courses, user accounts and the bug tracker.

## 2. Procedure

### A. Create a backup
1. Click **Backup & Recovery**, then **Create Backup Now**. (Terminal alternative: `python backup_db.py create`.)
2. The new file appears in the list with its row counts and a **Valid** badge.
3. Click **Download** and keep a copy somewhere else (another drive, USB or cloud storage). A backup stored only next to the database is lost with it.

### B. Restore a backup
1. Click **Restore** on the backup you want.
2. The page compares the rows now with the rows after the restore. Type `RESTORE` and click **Restore Database**.
3. The current database is saved first as a "Before restore" backup. If you restored the wrong file, restore that one to undo it.
4. Check the Dashboard, Members and Payments pages.

Terminal alternative when the website will not start: stop `python app.py`, then run `python backup_db.py restore FILENAME` and type `RESTORE`.

### C. Verify after a restore
Check the five tables the lab names: members, memberships, payments, attendance and expiration records (the row counts are on the Backup & Recovery page and in `python backup_db.py list`).

## 3. Recovery drill (Lab 44 activities 1-12)

**Run Recovery Drill** (or `python backup_db.py drill`) does the whole lab on a *temporary copy*, so real data is never touched. It adds sample data, backs up, deletes all business data, restores, and then compares every table with a checksum of every row, not just the row count.

The backup is taken after the sample data exists. The lab sheet lists the backup first, but a backup of an empty database would have nothing to recover.

Result of a run (on a database that already had 3 members):

| Step | Lab activity | Result |
|---|---|---|
| 2 | Record sample members | PASS - 3 members added |
| 3 | Create memberships | PASS - 3 memberships with expiration records |
| 4 | Record attendance | PASS - 2 visits |
| 5 | Record payments | PASS - 1 paid, 1 partial |
| 1 | Create a complete database backup | PASS - saved and checked |
| 6 | Simulate data loss | PASS - all five tables at 0 rows |
| 7 | Restore the database | PASS - integrity check passed |
| 8 | Verify members | PASS - 6 rows, checksum identical, Alpha/Bravo/Charlie found |
| 9 | Verify memberships | PASS - 6 rows, checksum identical, statuses active/active/pending |
| 10 | Verify payments | PASS - 5 rows, checksum identical, sample total 1,500.00 |
| 11 | Verify attendance | PASS - 5 rows, checksum identical, visits of 60 and 45 minutes |
| 12 | Verify expiration records | PASS - 6 rows, checksum identical, 3 sample records |

A test also proves the drill can fail: when the restore step loses a member on purpose, step 8 reports `MISMATCH`.

## 4. Safety rules built in

- Only the **Administrator** can open the page (Gym Manager and all other roles get Access Denied).
- Restore needs the typed word `RESTORE`.
- Only file names the system created are accepted (no folders, no `..`), so nobody can restore or download another file.
- A damaged file, or a SQLite file that is not a gym database, is marked **Damaged** and cannot be restored.
- Restore always saves the current data first.

## 5. Limits to know

- A restore returns **everything** to the backup's moment, including user accounts. Work done after the backup is lost (it stays in the "Before restore" file).
- On Render's free plan the disk is reset when the service redeploys or restarts, so backups made there can disappear. Use **Download** and keep the file.
- Backups are made when you click; there is no automatic schedule.
