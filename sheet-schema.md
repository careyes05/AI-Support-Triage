# Google Sheet Schema

The sheet is the system's durable record — every ticket from every priority level lands here, which makes it queryable for volume, trends, and open-ticket counts.

---

## Columns

Create these headers in row 1 before configuring the Zapier Sheets steps. Zapier reads the header row to populate its field mapping.

| Column | Type | Source |
|---|---|---|
| `Timestamp` | datetime | Zapier built-in (Zap ran at) |
| `From` | text | Gmail → From |
| `Subject` | text | Gmail → Subject |
| `Priority` | text | Static text, typed per branch |
| `Category` | text | Formatter (category) → Output |
| `Summary` | text | Formatter (summary) → Output |
| `Sentiment` | text | Formatter (sentiment) → Output |
| `Status` | text | Static text: `Open` |

---

## Sample rows

| Timestamp | From | Subject | Priority | Category | Summary | Sentiment | Status |
|---|---|---|---|---|---|---|---|
| 2026-03-27 09:14 | ops@merchantco.example | Invoice paid twice? | urgent | payment_issue | ACH invoice for August may have been debited twice. | frustrated | Open |
| 2026-03-27 10:02 | buyer@shopco.example | Net payment terms | low | general | Inquiry about available net payment terms. | neutral | Open |
| 2026-03-27 11:30 | admin@retailplus.example | Can't log in | urgent | account_access | Account locked since yesterday, cannot access dashboard. | frustrated | Open |
| 2026-03-27 13:45 | newuser@biz.example | API setup help | standard | onboarding | Needs help configuring API credentials for checkout. | positive | Open |

---

## Status column

Every row is written as `Open`. The field is there so tickets can be closed out manually in the sheet, which makes the open-ticket queries in [`sql/ticket_queries.sql`](./sql/ticket_queries.sql) meaningful.

A future version could close rows automatically — a second Zap watching for a reply in the Gmail thread, updating the matching row to `Resolved` — but manual works fine at low volume and avoids false closures.

---

## Setup note

Each Paths branch needs its own **Create Spreadsheet Row** action. Zapier does not share a terminal step across branches. Three branches means three Sheets steps, configured identically except for the static `Priority` value.
