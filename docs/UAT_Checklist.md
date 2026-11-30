# Gym Management System - User Acceptance Test (UAT) Checklist

**Definition.** User Acceptance Testing (UAT) is the final test where the people who will use the system (gym staff) check that it does what they need. The tester follows each step, compares the result with the *Expected result*, and marks **Pass** or **Fail**.

| Tester name | Role (login used) | Date | System version |
|---|---|---|---|
| ____________ | ____________ | ____________ | commit: ____________ |

**How to test.** Run `python app.py`, open http://127.0.0.1:5000, log in with the account named in each section. Tick one box per test. Write what went wrong in *Comments*.
Demo accounts: `admin / admin123`; `manager`, `reception`, `cashier`, `trainer`, `reports` / `password123`.

---

## 1. Functionality (login: admin)
| # | Steps | Expected result | Pass | Fail | Comments |
|---|---|---|---|---|---|
| 1.1 | Members > Register Member. Fill every field, save. | Member saved, a member number (GYM-000x) is shown. | ☐ | ☐ | |
| 1.2 | Plans > New Plan: 1 month, price 1,500. | Plan appears in the plan list as active. | ☐ | ☐ | |
| 1.3 | Memberships > Assign Plan to the new member. | A *pending* membership appears with the right end date. | ☐ | ☐ | |
| 1.4 | Billing > open the membership, apply 10% discount + 100 charges. | Total shows 1,450.00. | ☐ | ☐ | |
| 1.5 | Payments > record 1,450 in cash. | Payment saved, receipt opens, membership becomes *active*. | ☐ | ☐ | |
| 1.6 | Attendance > check the member in, then check out. | Visit saved with a duration. | ☐ | ☐ | |
| 1.7 | Renewals > search the member, renew. | A *pending* renewal starts the day after the current end date. | ☐ | ☐ | |

## 2. Usability (login: reception)
| # | Steps | Expected result | Pass | Fail | Comments |
|---|---|---|---|---|---|
| 2.1 | Find the register-member page using only the menu, without help. | Found in under 30 seconds. | ☐ | ☐ | |
| 2.2 | Register a member in under 2 minutes. | Form is clear; no confusing fields. | ☐ | ☐ | |
| 2.3 | Submit an empty form. | Messages say exactly what to fix. | ☐ | ☐ | |
| 2.4 | Click an Archive / Cancel button. | A confirmation question appears first. | ☐ | ☐ | |

## 3. Accuracy of calculations (login: cashier)
| # | Steps | Expected result | Pass | Fail | Comments |
|---|---|---|---|---|---|
| 3.1 | Price 1,000, 15% discount, 50 charges. | Total 900.00. | ☐ | ☐ | |
| 3.2 | Price 1,000, discount 200 (amount), 0 charges. | Total 800.00. | ☐ | ☐ | |
| 3.3 | Pay 300.50, then 400.25, then 299.25 on a 1,000 bill. | Balances 699.50, 299.25, 0.00; status ends *paid*. | ☐ | ☐ | |
| 3.4 | Try paying more than the balance. | Refused with a clear message; nothing saved. | ☐ | ☐ | |

## 4. Attendance accuracy (login: reception)
| # | Steps | Expected result | Pass | Fail | Comments |
|---|---|---|---|---|---|
| 4.1 | Check in a member with an active, paid membership. | Access Allowed. | ☐ | ☐ | |
| 4.2 | Check in the same member again. | Denied: Already Checked In. | ☐ | ☐ | |
| 4.3 | Check in a member with an expired membership. | Denied: Membership Expired. | ☐ | ☐ | |
| 4.4 | Check in a member whose membership is unpaid (pending). | Denied: Payment Required. | ☐ | ☐ | |
| 4.5 | Check out after about 30 minutes. | Duration shown is about 30 mins. | ☐ | ☐ | |

## 5. Payment accuracy
| # | Steps | Expected result | Pass | Fail | Comments |
|---|---|---|---|---|---|
| 5.1 | Compare a receipt with the billing page. | Same amounts, number and date. | ☐ | ☐ | |
| 5.2 | Open Reports > Revenue for today. | Total equals the sum of today's receipts. | ☐ | ☐ | |

## 6. Expiration accuracy (login: manager)
| # | Steps | Expected result | Pass | Fail | Comments |
|---|---|---|---|---|---|
| 6.1 | Expiration > "Within 7 Days". | Lists only memberships ending in 0-7 days. | ☐ | ☐ | |
| 6.2 | Expiration > "Expired" then **Run update**. | Lapsed memberships show *expired*. | ☐ | ☐ | |
| 6.3 | Notifications > Generate. | Reminders appear for 30/7/1 days and expired. | ☐ | ☐ | |

## 7. Reports (login: reports)
| # | Steps | Expected result | Pass | Fail | Comments |
|---|---|---|---|---|---|
| 7.1 | Open all four reports (members, memberships, attendance, revenue). | Each opens and shows totals. | ☐ | ☐ | |
| 7.2 | Change the date range. | Figures change to match the range. | ☐ | ☐ | |
| 7.3 | Spot-check three figures against the records. | They agree. | ☐ | ☐ | |

## 8. Performance
| # | Steps | Expected result | Pass | Fail | Comments |
|---|---|---|---|---|---|
| 8.1 | Open the member list, payments and a report. | Each page appears within about 2 seconds. | ☐ | ☐ | |
| 8.2 | Check in a member. | Done within about 1 second. | ☐ | ☐ | |

## 9. Reliability
| # | Steps | Expected result | Pass | Fail | Comments |
|---|---|---|---|---|---|
| 9.1 | Use the system for 30 minutes of normal work. | No crash or error page. | ☐ | ☐ | |
| 9.2 | Stop and restart `python app.py`. | All records are still there. | ☐ | ☐ | |
| 9.3 | Type nonsense in forms and addresses (e.g. `/members/abc`). | Friendly message, never a crash. | ☐ | ☐ | |

## 10. Security
| # | Steps | Expected result | Pass | Fail | Comments |
|---|---|---|---|---|---|
| 10.1 | Open any page without logging in. | Redirected to Login. | ☐ | ☐ | |
| 10.2 | Log in as `cashier`; try http://127.0.0.1:5000/members/ . | Access Denied (403). | ☐ | ☐ | |
| 10.3 | Enter a wrong password 5 times. | Account is temporarily locked. | ☐ | ☐ | |
| 10.4 | Click Log Out, then press the browser Back button. | Private pages are not shown again. | ☐ | ☐ | |
| 10.5 | Stay idle for 30 minutes. | You are logged out. | ☐ | ☐ | |

## 11. Interface design
| # | Steps | Expected result | Pass | Fail | Comments |
|---|---|---|---|---|---|
| 11.1 | Look at every menu page. | Consistent colors, headings and buttons. | ☐ | ☐ | |
| 11.2 | Shrink the browser to phone width. | Pages stay readable. | ☐ | ☐ | |
| 11.3 | Check that each role's menu shows only its own modules. | Hidden modules are not listed. | ☐ | ☐ | |

---
**Overall result:** ☐ Accepted  ☐ Accepted with conditions  ☐ Rejected

Tester signature: ____________________  Date: ____________
