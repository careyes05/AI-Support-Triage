# Python Implementation

A standalone version of the triage logic from the Zapier automation. The Zapier version is the production system; this exists so the logic is readable as code, testable without a Zapier account, and runnable in bulk against a file of emails.

---

## Setup

```bash
pip install -r requirements.txt

cp ../.env.example ../.env
# edit ../.env with your keys, then:
export OPENAI_API_KEY="sk-..."
export SLACK_WEBHOOK_URL="https://hooks.slack.com/..."   # optional
```

---

## Running it

**Dry run** — no API calls, uses the expected values in the sample file. Good for checking the routing and alert formatting:

```bash
python triage.py --input ../sample-data/emails.csv --output tickets.csv --dry-run
```

**Live run** — classifies each email with the model:

```bash
python triage.py --input ../sample-data/emails.csv --output tickets.csv
```

### Arguments

| Flag | Required | Description |
|---|---|---|
| `--input` | yes | CSV with `from`, `subject`, and `body` columns |
| `--output` | no | Where to append tickets (default `tickets.csv`) |
| `--dry-run` | no | Skip API calls, use expected values from input |

---

## Sample output

```
[1/10] Invoice paid twice?
  -> urgent / payment_issue / frustrated
  [urgent] Slack alert sent
[2/10] Net payment terms
  -> low / general / neutral
[3/10] Can't log in
  -> urgent / account_access / frustrated
  [urgent] Slack alert sent
...

Processed 10 tickets -> tickets.csv
  urgent    4
  standard  4
  low       2
```

---

## How it maps to the Zapier steps

| Zapier step | Python equivalent |
|---|---|
| Gmail trigger | Reading the input CSV |
| OpenAI: Send Message | `classify()` |
| Formatter × 3 | `parse_classification()` |
| Paths router | `route()` |
| Slack: Send DM | `send_slack_alert()` |
| Google Sheets: Create Row | `write_log()` |

---

## Differences from the Zapier version

**JSON parsing instead of regex.** The Zapier Formatter steps extract each field with a separate regex pass. Here, `json.loads()` handles all four at once, with the same regex patterns kept as a fallback for malformed responses.

**Validation.** Every field is checked against its allowed values. An unexpected value falls back to the middle option — `standard` priority, `general` category, `neutral` sentiment — rather than writing garbage into the log or letting a parse failure silently suppress a real urgent ticket.

**Code fence handling.** Models sometimes wrap JSON in markdown fences even when told not to. `strip_code_fences()` removes them rather than relying on prompt wording alone.

**Temperature 0.** Classification should be deterministic. The same email should always produce the same label.

**Alert failures don't halt the run.** A failed Slack post logs to stderr and processing continues. The ticket log is the durable record; a single missed notification shouldn't cost you the rest of the batch.
