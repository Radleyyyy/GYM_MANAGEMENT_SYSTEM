# GymPro Gym Management System - User Manual

For gym staff. Screens are described as they appear in the left menu. What you can open depends on your role (section 12).

## 1. System Introduction

GymPro keeps the records of a gym in one place:

- **Members**, with a member number such as `GYM-0001`.
- **Membership plans** (for example Monthly 1,000, Quarterly 2,700, Annual 9,000).
- **Memberships**: a member with a plan, a start date and an end date. The system calculates the end date and the fee.
- **Payments** and receipts, with discounts, extra charges and part payments.
- **Attendance**: who entered and left, and how long they stayed.
- **Expiration and renewal**: who is about to expire, reminders, and renewing.
- **Reports and a dashboard** for the manager.

**Life of a membership:** Pending (registered, not yet paid) -> **Active** (after the first payment) -> Expired (end date passed). It can also be Suspended or Cancelled.
**Only an Active membership lets a member in.**

Open the system with the address your administrator gives you (for example `https://your-gym.onrender.com`).

## 2. Login

1. Open the address. The login page appears.
2. Type your **username** and **password**, then click **Log In**.
3. You land on your home page: the Dashboard (Administrator, Gym Manager, Report Officer), Members (Receptionist, Trainer) or Payments (Cashier).

Good to know:
- 5 wrong passwords lock your username for 5 minutes. The Administrator can reset the password sooner.
- You are logged out automatically after 30 minutes without activity.
- Change your own password any time: click **Change Password** under your name (bottom of the left menu). Use 8 or more characters with letters and numbers.

## 3. Dashboard

Menu: **Dashboard**. It shows the state of the gym at a glance:

- **System Workflow**: the path from member to report.
- **Key Figures**: total members, active memberships, attendance today, renewals this month, revenue this month.
- Charts: new members per month, memberships by plan, attendance per month, revenue per month, payment methods.
- **Expiring Memberships**: who must renew soon.

Click **Refresh** to reload the figures. Figures are calculated live from the records.

## 4. Member Management

**Register a member** (menu **Register Member**)
1. Fill in the fields marked `*`: first name, last name, gender, date of birth, contact number, email, course. Address and emergency contact are optional.
2. Click **Register Member**. The success page shows the new member number.
3. Contact number and email must not belong to another member.

**Find a member** (menu **Members**): search by name, number, contact or email; filter by status. Click a member to open the **profile** with personal information, current membership, payment history and a **Check In** button.

**Edit**: on the profile click **Edit**, change, **Save Changes**.

**Member status** (profile buttons):
| Status | Meaning |
|---|---|
| Active | normal |
| Inactive (**Deactivate**) | cannot check in; history is kept |
| Archived (**Archive**) | no longer in the normal list; **Restore** brings the member back |

A member who still has an active membership cannot be deactivated or archived: cancel the membership first.

**Courses** (menu **Courses**): the list of courses offered in the member form. Add or edit courses here.

## 5. Membership Plans

Menu: **Plans**.

1. **Add Plan**: plan code (for example `MON`), name, **duration in months**, **price**, access type, description, benefits, status. Click **Save Plan**.
2. **Edit** changes a plan. Changing the price does **not** change memberships already registered: they keep the price they were sold at.
3. A plan can be made **Inactive** (hidden when registering memberships) or archived, but not while members have active memberships on it.
4. **Compare Plans**: tick plans and click **Compare Selected** (or **Compare All**) to see price per month and savings side by side.

## 6. Membership Registration

Menu: **Memberships** -> **Register a membership** (or **Register Membership** on a member's profile).

1. Choose the **member** and the **plan**.
2. Choose the **start date** (today or later, up to one year ahead).
3. The system shows the **expiration date** and the **fee**; you cannot type them, which prevents mistakes.
4. Save. The membership is **Pending** until it is paid. A member can have only one active membership at a time.

Membership list buttons: **Pay** (record a payment), **Suspend**, **Reactivate**, **Cancel**. A Pending membership can only be paid or cancelled. It becomes Active by the first payment.

## 7. Attendance

Menu: **Attendance**.

**Check in**
1. Type the member number or name and click **Search**, then **Check In** (or use **Check In** on the member's profile).
2. If the member may enter, a green confirmation shows the time and the expiration date.
3. If not, a red message says why:

| Message | What to do |
|---|---|
| Payment Required | the membership is not paid yet: send the member to the cashier |
| Membership Expired | renew it (section 10) |
| Membership Suspended / Cancelled | ask the manager |
| Membership Not Yet Active | the start date is in the future |
| No Membership | register a membership (section 6) |
| Member Inactive / Archived | reactivate the member (section 4) |
| Already Checked In | the member is already inside |

**Check out**: **Go to Check-Out**, find the member (everyone inside is listed with the time inside), click **Check Out**. The summary shows how long the visit lasted.
A visit that is still open after 12 hours is closed automatically (the member forgot to check out); it shows "Not recorded" as time out and does not count in averages.

**Attendance History**: search a member and click **View History** for every visit with date, times and duration.
**Monitoring**: who is inside now and check-ins per hour for a chosen date.

## 8. Payment

Menu: **Billing** (calculate) and **Payments** (records).

**Record a payment**
1. **Billing** lists memberships. Click a membership; or click **Pay** on the membership list or **Pay Now** on the member profile.
2. Enter an optional **discount** (an amount in pesos, or a percent) and any **additional charges**. The total updates as you type, or click **Calculate Bill** for a statement:
   `Total = Plan price - Discount + Additional charges`
3. Choose the **payment method** (Cash, Bank Transfer, E-wallet, Card).
4. Enter **Amount Paid**, or click **Pay Full Amount**. The balance and status (Paid or Partial) show before you save.
5. Click **Save Payment**. The **receipt** opens; click **Print Receipt**.

Rules: you cannot pay more than the balance; the discount cannot be more than the price. A **part payment** is allowed; pay the rest later with **Pay** again. The membership becomes **Active** with the first payment.

**Payments** menu: search and filter all payments, open any payment and its receipt again.

## 9. Expiration Monitoring

Menu: **Expiration**.

- Filters: **Active**, **Expiring Today**, **Within 7 Days**, **Within 30 Days**, **Expired**. Each shows days left, payment status and a **Renew** button.
- The system marks memberships **Expired** automatically once a day (and when you click **Run Status Update**).
- **Notifications** menu: reminders are created at 30, 7 and 1 day before the end date and when a membership expires. Click **Generate Reminders** to create them now, **Mark All Read** when done. A member who already renewed gets no reminder.

## 10. Membership Renewal

Menu: **Renewals** (or the **Renew** button on Expiration).

1. Search the member. Only members whose membership ends within **30 days**, or has already expired, can be renewed; for others the system explains how many days are left.
2. Click **Renew**, choose the renewal plan, check the new start date, end date and fee.
3. Click **Confirm Renewal**. The renewal starts the day after the current membership ends (or today if it already ended) and is **Pending** until its first payment (section 8).

## 11. Reports

Menu: **Reports**. Choose from:

| Report | Shows |
|---|---|
| Member Reports | total members, by gender, by age group, by registration month, member list |
| Membership Reports | new, renewed, active, expired memberships, by plan |
| Attendance Reports | visits, average duration, busiest days and hours, visits per member |
| Payment and Revenue Reports | daily, weekly, monthly revenue, by plan, by payment method, paid and unpaid balances |

Set **From** and **To** dates and click **Apply**; **Reset** returns to the default period. Click **Print Report** to print or save as PDF.

## 12. User Management

For the **Administrator** only (menu **Users**).

- **Add User**: username, full name, role, password (typed twice). The password must be 8 or more characters with letters and numbers and not an obvious one such as `password123`.
- **Edit**: change full name, role, or status. **Inactive** accounts cannot log in. You cannot deactivate yourself, and the last active Administrator cannot be demoted or deactivated.
- **Reset Password**: set a new password for someone who forgot theirs. This also removes a lock-out.
- Passwords are never displayed.

**Roles**

| Role | Can use |
|---|---|
| Administrator | everything, plus Users, Backup & Recovery |
| Gym Manager | everything except Users and Backup & Recovery |
| Receptionist | Members, Memberships, Renewals, Attendance; view Plans and Courses |
| Cashier | Billing and Payments |
| Trainer | Attendance; view Members |
| Report Officer | Dashboard and Reports (view only) |

**Backup & Recovery** (Administrator): **Create Backup Now** saves a complete copy of the data; **Download** keeps a copy elsewhere; **Restore** (type `RESTORE`) returns to a backup, after saving the current data first; **Run Recovery Drill** proves that recovery works without touching real data. Make a backup before any update and at least weekly.

## 13. Logout

Click **Log Out** under your name at the bottom of the left menu. Always log out on a shared computer. After logout the Back button does not show private pages.

## 14. Troubleshooting

| Problem | Cause and fix |
|---|---|
| "Invalid username or password" | check capital letters; after 5 failures wait 5 minutes or ask the Administrator to reset the password |
| "Too many failed attempts" | wait the minutes shown, or the Administrator uses Reset Password |
| "Please log in to continue" | you were logged out (30 minutes idle); log in again |
| Access Denied / 403 page | your role does not include that page (section 12); ask the Administrator |
| A member is refused at check-in | read the red message and use the table in section 7 |
| Member cannot be renewed | the membership has more than 30 days left; renew when it is closer to the end |
| "Contact number / email already registered" | another member uses it; search the member list, you may be registering twice |
| Cannot deactivate or archive a member | the member has an active membership; cancel it first |
| Payment refused | amount is more than the balance, discount more than the price, or a field is empty or not a number |
| A number looks wrong on a report | check the From and To dates, then click Apply |
| Page says "Something went wrong" | the problem was recorded; try again, and if it repeats tell the Administrator (details are in `logs/error.log`) |
| The system does not open | check the address starts with `https://`; wait a minute if the server was asleep; ask the Administrator to open `/health` |
| Data is missing after a restart | the server has no persistent disk; the Administrator restores the latest backup (Backup & Recovery) |

For anything else, report it in the **Bug Tracker** (Administrator and Gym Manager) with the steps that led to it.
