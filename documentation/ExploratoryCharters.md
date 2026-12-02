# Exploratory testing charters (manual, 30 minutes each)

Record, for each session: date, tester, browser, build (20.3.0), notes, bugs found (link to defect ID), questions, and evidence
(screenshot names). Nothing below is a result; the sections "Notes" stay empty until you test.

| # | Charter (explore ... with ... to discover ...) | Ideas to try |
|---|---|---|
| EX-1 | the registration page with unusual input to discover validation gaps | very long e-mail, Unicode names, paste password, password counter, browser autofill |
| EX-2 | the basket with rapid actions to discover state errors | double-click +, add item in two tabs, refresh during update, back button after checkout |
| EX-3 | the checkout flow with interruptions to discover data-loss or duplicate orders | back/forward, reload on summary, logout mid-flow, expired session |
| EX-4 | search with special characters to discover display or error problems | `<b>`, quotes, `%`, very long, emoji, empty, repeated Enter |
| EX-5 | keyboard-only and zoom 200 % use to discover accessibility barriers | Tab order, focus visibility, dialogs, snackbars readable |
| EX-6 | the contact form and CAPTCHA to discover feedback problems | wrong CAPTCHA, negative answer, 160+ characters |

Template for notes: **Charter / Start-End / Notes / Bugs / Issues / Follow-up**.
