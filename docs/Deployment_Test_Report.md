# Gym Management System - Deployment Test Report (Lab 45, Part B)

**Purpose.** After the system is deployed, the 10 main functions are tested on the deployed copy: login, member registration, plan registration, membership registration, payment, attendance, expiration, renewal, reports and dashboard.

## 1. How the test is run

`smoke_test.py` runs the same steps in three ways:

| Command | Where | Writes data? | Use it for |
|---|---|---|---|
| `python smoke_test.py` | a temporary copy of your database on your computer | yes, in the copy only (thrown away) | checking the code before you deploy |
| `python smoke_test.py --url https://YOUR-APP.onrender.com` | the deployed system | **no** (read-only) | checking that the deployed system is up, locked down and every page opens |
| `python smoke_test.py --url https://YOUR-APP.onrender.com --full` | the deployed system | **yes**: one "Smoke Test" member, plan, membership, payment and visit (asks you to type YES) | the complete 10-function test on the live system |

It asks for the administrator password (or reads `SMOKE_PASSWORD`); the password is never typed on the command line. Add `--report FILE.md` to save the results. Use the `https://` address: in production the login cookie works only over HTTPS.

## 2. The 10 functions and what is checked

| # | Function | Check | How a pass is decided |
|---|---|---|---|
| 1 | Login | wrong password refused, correct password accepted | the "Invalid username or password" message, then the Log Out button |
| 2 | Member registration | a member is saved and gets a member number | redirect to the success page; the profile shows `GYM-nnnn` |
| 3 | Plan registration | a 1-month plan of 1,500 is saved | the plan appears in the plan list |
| 4 | Membership registration | the plan is assigned; the membership is pending until paid | the membership appears with a Pay button |
| 5 | Payment | 1,500 - 10% + 100 = 1,450 is paid; the membership becomes Active | message "Payment recorded", amount 1,450.00, status Active |
| 6 | Attendance | check-in, a second check-in refused, check-out, history | "Already Checked In" shown; the visit is in the history |
| 7 | Expiration | the membership is in the expiration monitor | the member's name is listed under Active |
| 8 | Renewal | a renewal is saved, or refused with the reason when more than 30 days remain | pending renewal message, or "Renewal opens 30 days before it ends" |
| 9 | Reports | member, membership, attendance and revenue reports open | all four return 200; the new member is in the member report |
| 10 | Dashboard | the dashboard opens with its figures | "Total Members" is shown |

Also checked every time: the health check, that anonymous visitors are sent to the login page, the browser protection headers, all 23 main pages, and that logging out closes the pages again.

## 3. Result of the full test on the code (temporary copy of the database)

Run on 2026-12-02 with `python smoke_test.py --report docs/Deployment_Test_Report.md`-style output:

| # | Check | Result | Detail |
|---|---|---|---|
| 0 | System is running (health check, login required, browser protections) | PASS | /health 200; anonymous visit redirected to login |
| 1 | Login | PASS | wrong password refused, correct password accepted |
| 2 | Member registration | PASS | member GYM-0004 saved |
| 3 | Plan registration | PASS | plan saved (1,500 for 1 month) |
| 4 | Membership registration | PASS | membership saved as pending (unpaid) |
| 5 | Payment (1,500 - 10% + 100 = 1,450) and activation | PASS | payment recorded, membership Active |
| 6 | Attendance (check-in, duplicate refused, check-out, history) | PASS | visit recorded and closed |
| 7 | Expiration monitoring lists the new membership | PASS | membership found in the expiration monitor |
| 8 | Renewal | PASS | renewal saved as pending, waiting for its first payment |
| 9 | Reports (member, membership, attendance, revenue) | PASS | 4 reports open; the new member is in the member report |
| 10 | All 23 main pages open | PASS | 23 pages returned 200 |
| 11 | Dashboard shows the key figures | PASS | dashboard opened with its figures |
| 12 | Logout (pages are closed again) | PASS | after logout the members page redirects to login |

13 of 13 checks passed. The same steps were also run **over the network** against a real running copy of the system (the web client, not the test client), with the same result, in read-only mode and with `--full`.

In the code test the renewal step makes the new membership renewable first (it moves the end date to 5 days away), because a brand-new one-month membership cannot be renewed yet. On the deployed system with `--full` the same step proves the opposite, that the rule refuses an early renewal and explains why.

## 4. Your result on the deployed system (fill in after you deploy)

| Item | Value |
|---|---|
| Address | https://______________________ |
| Date and time of the test | ____________________ |
| Command used | `python smoke_test.py --url ... ` / `--full` |
| Checks passed | ____ of 13 |
| `/health` shows | `{"database":"ok","status":"ok"}` yes / no |
| Tested by | ____________________ |

Paste or attach the output of `python smoke_test.py --url https://... --report Deployed_Test_Result.md`.

## 5. Automated tests behind this report

`python -m tests.report deploy` runs 28 automated tests and saves `test_reports/Deployment_Test_Report.md`: user management, production start-up rules, the health check, the deployment test itself (including that it catches a broken page and a wrong password) and the Lab 45 documents.
