# Zapier Build Guide

How to build this automation from scratch. Nine steps, roughly an hour if nothing goes wrong. [`troubleshooting.md`](./troubleshooting.md) covers what goes wrong.

**Prerequisites:** Zapier account (Paths requires a paid plan), Gmail account, OpenAI API key, Google Sheet, Slack workspace.

---

## Step 1 — Gmail trigger

| Setting | Value |
|---|---|
| App | Gmail |
| Trigger event | New Email Matching Search |
| Search string | `to:support@yourcompany.com` |

Test the trigger. At least one matching email must exist in the inbox or Zapier has no sample data for later steps.

---

## Step 2 — OpenAI classification

| Setting | Value |
|---|---|
| App | OpenAI (ChatGPT) |
| Action event | **Send Message** |
| Model | `gpt-4o-mini` |
| User Message | Classifier prompt + Gmail Body Plain |

Paste the contents of [`prompts/classifier_prompt.txt`](./prompts/classifier_prompt.txt) into the User Message field. Then click the `+` button at the end of the field and insert **Gmail → Body Plain** where the prompt reads `{{EMAIL_BODY}}`.

Use `Send Message`, not `Send Prompt`. `Send Prompt` calls the legacy completions endpoint and fails on every modern chat model.

**Test before continuing.** Check Data Out — you should see clean JSON:

```json
{"category": "payment_issue", "priority": "urgent", "summary": "...", "sentiment": "frustrated"}
```

If you see unrelated code or HTML instead, the email body isn't reaching the model. See troubleshooting #1.

---

## Steps 3–5 — Formatter extraction

Three **Formatter by Zapier** steps, each with action event **Text** and transform **Extract Pattern**.

| Step | Field | Input | Pattern |
|---|---|---|---|
| 3 | category | OpenAI → Output Text | `"category": "(\w+)"` |
| 4 | summary | OpenAI → Output Text | `"summary": "([^"]+)"` |
| 5 | sentiment | OpenAI → Output Text | `"sentiment": "(\w+)"` |

All three read the OpenAI Output Text — never the Prompt field, never another Formatter's output.

Test each one. The output should be a single clean value. Details in [`formatter-patterns.md`](./formatter-patterns.md).

---

## Step 6 — Paths router

Add **Paths by Zapier**. Zapier creates three branches.

| Branch | Conditions (all on OpenAI → Output Text) |
|---|---|
| Path A | contains `urgent` |
| Path B | contains `standard` AND does not contain `urgent` |
| Path C | contains `low` AND does not contain `urgent` AND does not contain `standard` |

Two things that silently break this:

- **Every condition row needs its source dropdown set**, including rows inside `And` blocks. A blank source fails silently — the row looks complete but does nothing.
- **Conditions must read the OpenAI output, not the Prompt field.** The prompt contains all three priority words as part of its instructions, so a condition reading the prompt matches every email.

Test each path. A correctly configured branch shows "Your path would have continued for this test data."

---

## Step 7 — Slack alert (Path A only)

Inside Path A, before the Sheets step:

| Setting | Value |
|---|---|
| App | Slack |
| Action event | Send Direct Message |
| To Username | Your Slack user |
| Message Text | See [`slack-alert.md`](./slack-alert.md) |

Paths B and C get no Slack step.

---

## Steps 8–10 — Google Sheets logging

A **Create Spreadsheet Row** action inside each of the three branches. Zapier does not share a terminal step across branches.

Set up the sheet headers first — see [`sheet-schema.md`](./sheet-schema.md). Then map:

| Column | Source |
|---|---|
| Timestamp | Zapier built-in (Zap ran at) |
| From | Gmail → From |
| Subject | Gmail → Subject |
| Priority | **Static text** — `urgent` / `standard` / `low` per branch |
| Category | Formatter (category) → Output |
| Summary | Formatter (summary) → Output |
| Sentiment | Formatter (sentiment) → Output |
| Status | Static text — `Open` |

Priority is typed by hand, not mapped. Each branch only runs for one priority level, so hardcoding it is accurate and removes a step.

---

## Final test

Send a real email to the support address describing a payment failure. Confirm:

1. The Zap triggers
2. OpenAI returns `"priority": "urgent"`
3. Path A runs, B and C don't
4. The Slack DM arrives with every field populated
5. A row lands in the sheet

Then repeat with a low-priority email and confirm Path C runs with no Slack alert.
