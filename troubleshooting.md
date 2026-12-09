# Troubleshooting Log

Every bug hit while building this, with the symptom, the cause, and the fix. Most of these are not obvious from Zapier's documentation.

---

## 1. Model returns code and HTML instead of JSON

**Symptom:** The OpenAI step's Data Out shows hundreds of lines of unrelated Python, API examples, and HTML — nothing resembling the requested JSON.

**Cause:** Two separate problems producing the same symptom.

First, the email body was never passed to the model. The prompt field contained only the classifier instructions, with no email appended. Given instructions and no input, the model free-associates — it produced documentation-style examples of what a classifier might look like.

Second, the model was set to a string that didn't correspond to a working chat model, so output was unconstrained.

**Fix:** Append the Gmail Body Plain field to the end of the prompt using the `+` button, and set the model to a current chat model (`gpt-4o-mini`).

**Lesson:** Garbage output from an LLM step is usually an input problem, not a prompt-wording problem. Check what the model actually received before rewriting instructions.

---

## 2. `This is a chat model and is not supported in the v1/completions endpoint`

**Symptom:** The OpenAI step fails on test with that error after switching models.

**Cause:** Zapier's OpenAI integration offers both `Send Prompt` and `Send Message` as action events. `Send Prompt` calls the legacy `/v1/completions` endpoint, which every modern chat model rejects.

**Fix:** Change the action event from `Send Prompt` to `Send Message` in the step's Setup tab. The prompt moves into the User Message field.

**Lesson:** When a model and an integration disagree, check which API endpoint the integration is calling. Legacy actions linger in integrations long after the underlying API deprecates them.

---

## 3. Every email routes down the urgent path

**Symptom:** All three path conditions use `contains`, and every email — including obviously low-priority ones — matches Path A.

**Cause:** The path conditions were reading the `Prompt` field rather than the model's response. The classifier prompt contains the literal words `urgent`, `standard`, and `low` as part of its instructions:

```
Urgent = payment failures, account locked, fraud suspicion.
Standard = questions, requests, bugs.
Low = general feedback, FYI emails.
```

Every condition matched on every email, because the prompt text never changes.

**Fix:** Change the condition's source dropdown from `Prompt` to the OpenAI step's response output field.

**Lesson:** In a system where instructions and output travel together, a text match on the wrong field matches on the instructions. This one took the longest to spot because the conditions looked correct in isolation.

---

## 4. One email routes down multiple paths at once

**Symptom:** A single email produces two or three rows in the sheet — logged as urgent *and* standard.

**Cause:** Zapier Paths evaluates every branch independently. Branches are not mutually exclusive by default. The model's full JSON response contains the priority key's allowed values, so a `contains` check for `standard` matched even when priority was `urgent`.

**Fix:** Add negative conditions so each branch excludes higher-priority matches:

| Branch | Conditions |
|---|---|
| Path A | contains `urgent` |
| Path B | contains `standard` AND does not contain `urgent` |
| Path C | contains `low` AND does not contain `urgent` AND does not contain `standard` |

**Lesson:** Branching tools that evaluate conditions independently require explicit mutual exclusion. Don't assume a router picks one winner.

---

## 5. All three paths report "Path did not run as the rule conditions were not met"

**Symptom:** After adding the negative conditions, nothing routes anywhere.

**Cause:** Each `And` block in Zapier's condition builder has three inputs: source field, operator, value. When a new `And` row is added, the source dropdown starts empty. The operator and value were filled in, but the source was left blank — and a condition with no source field silently fails rather than erroring.

The UI gives no visual warning. The rows look complete.

**Fix:** Set the source dropdown on every condition row, including rows inside `And` blocks.

**Lesson:** Worth checking every input on a multi-part condition, not just the ones you typed into. Silent failures from empty fields are the hardest class of bug to see.

---

## 6. Spreadsheet cell contains the entire JSON blob

**Symptom:** The Category column reads `{"category": "payment_issue", "priority": "urgent", ...}` instead of `payment_issue`.

**Cause:** The Sheets field was mapped directly to the OpenAI output, which is one unparsed string.

**Fix:** Insert a Formatter step using Extract Pattern to pull the single value, and map the Sheets column to the Formatter's output. See [`formatter-patterns.md`](./formatter-patterns.md).

---

## 7. Summary column shows only one word

**Symptom:** The Summary column reads `ACH` instead of the full sentence.

**Cause:** The summary Formatter used the pattern `"summary": "(\w+)"`. `\w+` stops at the first space.

**Fix:** Change the pattern to `"summary": "([^"]+)"` — match everything up to the closing quote.

---

## 8. Formatter returns nothing

**Symptom:** The Formatter step tests successfully but outputs an empty value.

**Causes, in order of likelihood:**

1. Input is pointed at the Prompt field rather than the model's Output Text
2. The pattern was pasted with smart quotes (`"` `"`) instead of straight quotes (`"`), usually after a round trip through a word processor
3. A missing backslash in `\w+`

---

## 9. Slack alert arrives with blank fields

**Symptom:** The DM fires but shows `Summary:` with nothing after it.

**Cause:** The Slack message's merge fields were mapped to Formatter steps that hadn't been tested yet, so Zapier had no sample value to bind.

**Fix:** Test each Formatter step individually before configuring the Slack message, then re-map the fields.

---

## Debugging approach

The pattern across all nine: **inspect the actual data moving between steps, rather than reasoning about what should be moving.**

Zapier's Data In / Data Out tabs on each step are the only reliable source of truth. Several of these bugs — the empty condition source, the prompt-vs-response mismatch — were invisible in the configuration UI and obvious the moment the real payload was examined.

Working method:

1. Test each step in isolation before testing the whole Zap
2. Read Data Out on every step, not just the failing one
3. When a text match behaves unexpectedly, print the string being matched against
4. Fix one variable at a time
