# Formatter Patterns

The OpenAI step returns the full JSON object as a single text string:

```
{"category": "payment_issue", "priority": "urgent", "summary": "ACH payment failed twice.", "sentiment": "frustrated"}
```

Mapping that string straight into a spreadsheet column puts the entire blob into one cell. Each field needs its own extraction step.

---

## Zapier setup

Three **Formatter by Zapier** steps, each configured identically except for the pattern.

| Setting | Value |
|---|---|
| Action event | Text |
| Transform | Extract Pattern |
| Input | OpenAI step → **Output Text** |

**Input must always be the OpenAI Output Text** — not the Prompt field, and not a previous Formatter's output. Each Formatter reads the same source string independently.

---

## The patterns

| Step | Field | Pattern | Example output |
|---|---|---|---|
| 3 | category | `"category": "(\w+)"` | `payment_issue` |
| 4 | summary | `"summary": "([^"]+)"` | `ACH payment failed twice this morning.` |
| 5 | sentiment | `"sentiment": "(\w+)"` | `frustrated` |

### Why summary uses a different pattern

`\w+` matches word characters only — letters, digits, underscore. It stops at the first space.

| Pattern | Matches | Fails on |
|---|---|---|
| `(\w+)` | `urgent`, `payment_issue`, `frustrated` | Anything with a space |
| `([^"]+)` | Any run of characters up to the next quote | — |

The summary is a full sentence with spaces and punctuation, so it needs `[^"]+` — "everything that isn't a quote mark." Using `\w+` on the summary returns only its first word.

---

## Priority is not extracted

There is no Formatter for priority. Each Paths branch only executes for one priority level, so the value is typed as static text inside that branch's Google Sheets step:

| Branch | Priority cell value |
|---|---|
| Path A | `urgent` |
| Path B | `standard` |
| Path C | `low` |

Equally accurate, one fewer step to maintain.

---

## Common failures

**Output is blank.** The pattern found no match. Check that Input points at the OpenAI Output Text and that the pattern was pasted with straight quotes (`"`) rather than smart quotes (`"` `"`). A copy-paste through a word processor is the usual culprit.

**Output is the whole JSON string.** The field was mapped to the OpenAI step directly instead of to the Formatter's output.

**Summary is one word.** The summary Formatter is using `\w+` instead of `[^"]+`.
