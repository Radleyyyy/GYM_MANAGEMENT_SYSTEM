# Gym Management System - Deployment Checklist (Lab 45, Part A)

Check the computer's own opinion at any time with `python deploy_check.py`. It reports PASS, WARN (fix before real use) or FAIL (must fix) for every item below.

## 1. Production database

- [ ] `GYM_ENV=production` is set. A new production database holds only the tables, the plans, the courses and the payment methods: **no demo members, memberships, payments or attendance**.
- [ ] `DATABASE_PATH` points to a folder on a **persistent disk** (for example `/var/data/gym.db`). Without a persistent disk the database is erased every time the server restarts or redeploys.
- [ ] `python deploy_check.py` says *Integrity check, required tables, no broken links: PASS* and *No leftover demo or test members: PASS*.
- [ ] Reference data reviewed: Plans (prices and durations are right), Courses, payment methods.

## 2. Application configuration

| Setting | Value | Why |
|---|---|---|
| `GYM_ENV` | `production` | turns on the production rules below |
| `SECRET_KEY` | 32+ random characters (`python -c "import secrets; print(secrets.token_hex(32))"`) | signs the login cookie; the system **refuses to start** with the default or a short key |
| `ADMIN_PASSWORD` | 8+ characters, letters and numbers | password of the first administrator; refused if weak (needed only the first time) |
| `DATABASE_PATH`, `BACKUP_DIR`, `LOG_DIR` | folders on the persistent disk | database, backups and error log survive restarts |
| Start command | `gunicorn app:app` | production web server (Flask's own server is for development only) |
| Health check path | `/health` | the host restarts the system if it stops answering |

## 3. User accounts

- [ ] The first administrator was created from `ADMIN_PASSWORD` (not `admin123`).
- [ ] Production creates **no demo accounts**. If you are moving an existing development database to production, log in as admin, open **Users**, create the real staff accounts, then set every demo account (manager, reception, cashier, trainer, reports) to **Inactive**, and change the admin password with **Change Password**.
- [ ] Each person has their own account and the lowest role that lets them work (Receptionist, Cashier, Trainer, Report Officer; only the owner is Administrator).
- [ ] `deploy_check.py`: *No account still uses a default password: PASS*, *Demo accounts removed: PASS*.

## 4. Security settings

| Setting | Where | Status |
|---|---|---|
| Passwords stored as hashes, 8+ characters, weak ones refused | `models/user_model.py` | built in |
| Lock-out for 5 minutes after 5 wrong passwords | `models/user_model.py` | built in |
| Login required on every page; roles limit each module | `controllers/auth.py`, `rbac.py` | built in |
| Login cookie: HttpOnly, SameSite=Lax, **Secure (HTTPS only)** in production | `config.py` | automatic with `GYM_ENV=production` |
| Session ends after 30 minutes without activity | `config.py` | built in |
| Cross-site form posts refused | `app.py` | built in |
| Browser protection headers, no caching of private pages | `app.py` | built in |
| Debug mode off in production; errors show a friendly page, details go to `logs/error.log` | `app.py`, `errors.py` | automatic |
| HTTPS | the host (Render provides it) | use the `https://` address |

## 5. Database backup

- [ ] Before the first real use: log in as admin, open **Backup & Recovery**, click **Create Backup Now**, then **Download** the file and keep it somewhere else (see `Backup_and_Recovery_Procedure.md`).
- [ ] **Run Recovery Drill** passes all 12 steps on the server.
- [ ] A backup is made (and downloaded) before every update of the system and at least weekly.

## 6. Required libraries

`requirements.txt` lists what the server installs with `pip install -r requirements.txt`:

| Library | Use |
|---|---|
| Flask | the web framework (includes Werkzeug and Jinja2) |
| gunicorn | production web server (does not run on Windows; the Linux server uses it) |

Python 3.9 or newer. SQLite is part of Python, so no database server is needed.

## 7. Application assets

- [ ] `static/style.css` and the 46 page templates load (`deploy_check.py`: *All page templates load*, *Every static file used by a page exists*).
- [ ] `database/schema.sql` is present (it creates a new database).
- [ ] The code is pushed to GitHub and the host deploys from the `main` branch.

## 8. Deployment checklist (final)

| # | Step | Done |
|---|---|---|
| 1 | Create the web service on the host from the GitHub repository | [ ] |
| 2 | Set build command, start command, health check path | [ ] |
| 3 | Set the environment variables (section 2) | [ ] |
| 4 | Attach the persistent disk and point `DATABASE_PATH`, `BACKUP_DIR`, `LOG_DIR` to it | [ ] |
| 5 | Deploy; open the `https://` address; `/health` shows `{"database":"ok","status":"ok"}` | [ ] |
| 6 | `python smoke_test.py --url https://YOUR-APP...` passes (Lab 45 Part B) | [ ] |
| 7 | Create the real user accounts; deactivate demo accounts; change the admin password | [ ] |
| 8 | Create a backup, download it, run the Recovery Drill | [ ] |
| 9 | Give users the User Manual | [ ] |
| 10 | Note the date and version (git commit) that went live | [ ] |

## Known limits

- Render's free plan has no persistent disk: the database and backups are erased on every restart or redeploy. Use a paid plan with a disk for real data; for a class demonstration the free plan is fine if you accept that the data resets.
- The failed-login lock-out and the once-a-day expiration update live in memory, so they restart with the server. Both rebuild themselves automatically.
