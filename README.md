# GymPro - Gym Management System

A web system for running a gym: members, membership plans, memberships, billing and payments, attendance, expiration and renewal, reports, a dashboard, user accounts, backup and recovery.
Built with Python Flask and SQLite for IM101 (Advanced Database Systems), Saint Mary's University.

## Modules

Members · Membership Plans · Courses · Memberships · Renewals · Attendance (check-in, check-out, history, monitor) · Billing · Payments and receipts · Expiration monitoring and notifications · Reports (members, memberships, attendance, revenue) · Dashboard · Users and roles · Backup and Recovery · Bug Tracker

## Run it on your computer (Windows, VS Code)

Run these one at a time in the VS Code terminal, from the project folder:

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000 and log in. The first start creates `database/gym.db` with demo data.

| Username | Password | Role |
|---|---|---|
| admin | admin123 | Administrator |
| manager, reception, cashier, trainer, reports | password123 | Gym Manager, Receptionist, Cashier, Trainer, Report Officer |

These demo accounts exist only in development. Change passwords under **Change Password** (everyone) or **Users** (Administrator).

## Tests

```
python -m unittest discover -s tests -t .      all automated tests
python -m tests.report deploy                  one report file per lab in test_reports/ (unit, integration, e2e, uat, bugs, backup, deploy)
python smoke_test.py                           the 10-function deployment test on a temporary copy of your database
python deploy_check.py                         the deployment checklist, checked by the computer
```

## Deploy (for example on Render)

| Setting | Value |
|---|---|
| Build command | `pip install -r requirements.txt` |
| Start command | `gunicorn app:app` |
| Health check path | `/health` |
| `GYM_ENV` | `production` |
| `SECRET_KEY` | a random text of 32+ characters |
| `ADMIN_PASSWORD` | the first administrator's password (8+ characters, letters and numbers) |
| `DATABASE_PATH`, `BACKUP_DIR` | folders on a persistent disk, e.g. `/var/data/gym.db`, `/var/data/backups` |

With `GYM_ENV=production` the system refuses to start with an unsafe secret key, creates no demo accounts or demo members, makes the login cookie HTTPS-only and turns debug off.
Full steps: `docs/Deployment_Checklist.md`. After deploying, test the live system:

```
python smoke_test.py --url https://YOUR-APP.onrender.com
```

## Documents (docs folder)

| File | Content |
|---|---|
| `User_Manual.md` | How to use every part of the system (14 sections) |
| `Deployment_Checklist.md` | Deployment preparation (Lab 45 Part A) |
| `Deployment_Test_Report.md` | Deployment tests (Lab 45 Part B) |
| `Final_Demonstration_Guide.md` | Script for the final demonstration (Lab 45 Part D) |
| `Backup_and_Recovery_Procedure.md` | Backup and restore procedure (Lab 44) |
| `Bug_Tracking_Report.md` | Bugs found, fixed and retested (Lab 43) |
| `UAT_*.md` | User acceptance testing (Lab 42) |

## Folders

`controllers` (pages and routes) · `models` (database logic) · `templates` (HTML) · `static` (CSS) · `database` (schema and `gym.db`) · `tests` · `test_reports` · `docs` · `backups` (created when you back up)
