# Final Demonstration Guide (Lab 45, Part D)

Flow: LOGIN -> REGISTER MEMBER -> CREATE MEMBERSHIP PLAN -> ASSIGN MEMBERSHIP -> CALCULATE FEE -> PROCESS PAYMENT -> ACTIVATE MEMBERSHIP -> MEMBER CHECK-IN -> MEMBER CHECK-OUT -> VIEW ATTENDANCE -> MONITOR EXPIRATION -> RENEW MEMBERSHIP -> GENERATE REPORTS -> VIEW DASHBOARD -> LOGOUT.

**Before you start**
- Open the system (local `python app.py` at http://127.0.0.1:5000 or your Render address) with demo data loaded.
- Log in as `admin` (administrator) so every menu is visible.
- Demo members already in the data: Juan (GYM-0001, active), Maria Santos (GYM-0002, expired), Pedro Reyes (GYM-0003, ends in about 5 days, so he can be renewed).
- Use the new member (steps 2 to 10) for the main story and Pedro for the renewal (step 12).

### 1. LOGIN
Click: open the address, type username and password, click **Log In**.
Show: a wrong password is refused first; then the correct one opens the Dashboard.
Say: every page needs a login, and each role sees only its own menu.

### 2. REGISTER MEMBER
Click: **Register Member**. Fill in all required fields (use a new name, contact number and email). Click **Register Member**.
Show: the success page with the new member number (for example `GYM-0004`). Try the same email again to show the duplicate is refused.

### 3. CREATE MEMBERSHIP PLAN
Click: **Plans** -> **Add Plan**. Code `DEMO`, name `Demo Monthly`, duration 1 month, price 1500, status Active. Click **Save Plan**.
Show: the plan in the list; open **Compare Plans** for a quick comparison.

### 4. ASSIGN MEMBERSHIP
Click: **Memberships** -> register a membership. Choose the new member, the `Demo Monthly` plan, start date today. Save.
Show: the end date and fee are calculated by the system, not typed. Status is **Pending**.

### 5. CALCULATE FEE
Click: **Billing**, open the new membership. Discount type Percent, discount 10, additional charges 100. Click **Calculate Bill**.
Show: 1,500 - 10% (150) + 100 = **1,450.00**.

### 6. PROCESS PAYMENT
Click: **Record Payment**. Method Cash, click **Pay Full Amount**, then **Save Payment**.
Show: the receipt with the amount, balance 0.00 and status Paid. Click **Print Receipt** if time allows.

### 7. ACTIVATE MEMBERSHIP
Click: **Memberships** (or the member's profile).
Show: the status changed from Pending to **Active** automatically after the first payment.
Contrast (optional): try to check in a different member with an unpaid membership: "Payment Required".

### 8. MEMBER CHECK-IN
Click: **Attendance**, type the member number, **Search**, **Check In**.
Show: the green confirmation with time and expiration date. Check in again to show "Already Checked In". Then search Maria Santos (GYM-0002): **Membership Expired**, access denied.

### 9. MEMBER CHECK-OUT
Click: **Go to Check-Out**, find the member in the "inside now" list, click **Check Out**.
Show: the visit summary with the duration.

### 10. VIEW ATTENDANCE
Click: **Attendance History** (search the member, **View History**) and **Monitor**.
Show: the new visit with date, time in, time out and duration; check-ins per hour on the monitor.

### 11. MONITOR EXPIRATION
Click: **Expiration**, then the filters **Within 7 Days** and **Expired**.
Show: Pedro Reyes (about 5 days left) and Maria Santos (expired). Click **Notifications** -> **Generate Reminders** to show the reminders.

### 12. RENEW MEMBERSHIP
Click: **Renew** beside Pedro Reyes (or **Renewals**, search `GYM-0003`). Choose the plan, click **Confirm Renewal**.
Show: the new period starts the day after the old one ends and is Pending until paid. Point out that the member from step 4 cannot be renewed yet ("renewal opens 30 days before it ends"): the business rule at work.

### 13. GENERATE REPORTS
Click: **Reports**, open Member, Membership, Attendance and Payment and Revenue reports; set From and To dates, **Apply**; **Print Report**.
Show: the new member, today's visit and the 1,450.00 payment appear in the reports.

### 14. VIEW DASHBOARD
Click: **Dashboard**, then **Refresh**.
Show: Key Figures (total members, active memberships, attendance today, revenue) and charts all include the data just created.

### 15. LOGOUT
Click: **Log Out**.
Show: back on the login page; press the browser Back button: private pages stay closed.

**If something goes wrong:** run `python deploy_check.py` and `python smoke_test.py` before the demonstration; both finish in seconds and confirm every step above works.
