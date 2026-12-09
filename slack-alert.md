# Urgent Slack Alerts

When an email is classified `urgent`, the operator gets a private Slack message before the ticket is logged. This is what turns the system from a passive log into something that actually changes response time.

---

## Why this step matters

A logged ticket is only useful if someone reads the log. An urgent payment failure that arrives at 4:55pm sits unseen until the next inbox sweep — which might be the next morning. The Slack alert closes that gap to seconds.

The alert carries the AI-generated summary, not just the subject line. Subject lines are frequently useless ("Question", "Help", "Hi"). The summary tells the operator whether to act now:

| Subject line | AI summary |
|---|---|
| "Question" | ACH payment failed twice this morning and the merchant needs a refund |
| "Hi" | Account locked out since yesterday, buyer cannot complete checkout |
| "Urgent!!!" | Asking whether net-60 terms are available (not actually urgent) |

That last row is worth noting — the model reads the content, not the panic in the subject line.

---

## Where it goes in the Zap

The Slack action lives **inside Path A only**, positioned **before** the Google Sheets step in that branch.

```
Paths router
  │
  ├── Path A (urgent)
  │     ├── Slack: Send Direct Message   ← this step
  │     └── Google Sheets: Create Row
  │
  ├── Path B (standard)
  │     └── Google Sheets: Create Row
  │
  └── Path C (low)
        └── Google Sheets: Create Row
```

Paths B and C get no Slack step. If every ticket pings you, the alert stops meaning anything.

---

## Configuration

**App:** Slack
**Action event:** Send Direct Message

| Field | Value | Notes |
|---|---|---|
| To Username | Your own Slack user | A DM, not a channel post — keeps customer details out of a shared channel |
| Message Text | See template below | Mix of static text and mapped fields |
| Send as a bot | Yes | Avoids needing a user token |
| Include a link to this Zap | Off | Keeps the message clean |

### Message template

```
:rotating_light: Urgent support ticket

From: {{1. Gmail: From}}
Subject: {{1. Gmail: Subject}}

Summary: {{4. Formatter: summary output}}
Category: {{3. Formatter: category output}}
Sentiment: {{5. Formatter: sentiment output}}
```

Each `{{...}}` is inserted using the `+` button in the Slack message field, not typed by hand. Step numbers depend on your Zap's actual layout — map to the step, not the number.

### What it renders as

```
🚨 Urgent support ticket

From: ops@merchantco.example
Subject: Invoice paid twice?

Summary: ACH invoice for August may have been debited twice and
         the merchant needs one payment reversed before books close.
Category: payment_issue
Sentiment: frustrated
```

---

## Design decisions

**DM over channel post.** Support emails contain customer identifiers and business details. A DM to the on-call operator keeps that out of a shared channel's searchable history. If a team needs shared visibility, a private channel with restricted membership is the next step up — not a general `#support` channel.

**Alert before logging.** The Slack step runs first so that if the Sheets write fails for any reason, the human has still been notified. The notification is the time-sensitive half; the log can be reconciled later.

**Urgent only.** Three priority tiers exist so that two of them can be quiet. Alerting on `standard` would reproduce the original problem — an undifferentiated stream of notifications that nobody reads closely.

---

## Testing

1. Send a test email to the support inbox describing a payment failure
2. Confirm the OpenAI step returns `"priority": "urgent"`
3. Confirm Path A shows "Your path would have continued for this test data"
4. Confirm the Slack DM arrives with all fields populated — no empty values, no raw `{{...}}` placeholders
5. Confirm the row still lands in Google Sheets after the Slack step

If the Slack message arrives with blank fields, the Formatter outputs aren't mapped correctly — see [`troubleshooting.md`](./troubleshooting.md).
