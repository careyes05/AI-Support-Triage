"""
AI support ticket triage -- Python reference implementation.

Mirrors the Zapier automation documented in this repo: classify an email with
an LLM, send a Slack alert if it's urgent, and append a row to a CSV log.

The Zapier version is the production system. This exists so the logic is
readable as code, testable without a Zapier account, and runnable in bulk
against a file of emails.

Usage:
    export OPENAI_API_KEY="sk-..."
    export SLACK_WEBHOOK_URL="https://hooks.slack.com/..."   # optional

    python triage.py --input ../sample-data/emails.csv --output tickets.csv
    python triage.py --input ../sample-data/emails.csv --output tickets.csv --dry-run

Dependencies:
    pip install openai requests
"""

import argparse
import csv
import json
import os
import re
import sys
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path

PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "classifier_prompt.txt"

MODEL = "gpt-4o-mini"

VALID_PRIORITIES = {"urgent", "standard", "low"}
VALID_CATEGORIES = {
    "payment_issue",
    "account_access",
    "onboarding",
    "billing",
    "general",
}
VALID_SENTIMENTS = {"frustrated", "neutral", "positive"}

CSV_COLUMNS = [
    "timestamp",
    "sender",
    "subject",
    "priority",
    "category",
    "summary",
    "sentiment",
    "status",
]


@dataclass
class Classification:
    """The four fields the model returns for each email."""

    priority: str
    category: str
    summary: str
    sentiment: str


@dataclass
class Ticket:
    """A classified email, ready to write to the log."""

    timestamp: str
    sender: str
    subject: str
    priority: str
    category: str
    summary: str
    sentiment: str
    status: str = "Open"


def load_prompt() -> str:
    """Read the classifier prompt from the prompts directory."""
    if not PROMPT_PATH.exists():
        sys.exit(f"Prompt file not found: {PROMPT_PATH}")
    return PROMPT_PATH.read_text()


def strip_code_fences(text: str) -> str:
    """
    Remove markdown code fences the model sometimes wraps JSON in.

    Models are inconsistent about this even when the prompt says to return
    raw JSON, so handle it rather than tightening the prompt and hoping.
    """
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    return text.strip()


def parse_classification(raw_output: str) -> Classification:
    """
    Parse the model's response into a Classification.

    Tries JSON first. Falls back to regex extraction -- the same patterns the
    Zapier Formatter steps use -- if the JSON is malformed. Validates every
    field against its allowed values and falls back to a safe default rather
    than writing garbage into the log.
    """
    cleaned = strip_code_fences(raw_output)

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        data = {
            "priority": _extract(r'"priority":\s*"(\w+)"', cleaned),
            "category": _extract(r'"category":\s*"(\w+)"', cleaned),
            "summary": _extract(r'"summary":\s*"([^"]+)"', cleaned),
            "sentiment": _extract(r'"sentiment":\s*"(\w+)"', cleaned),
        }

    priority = _validate(data.get("priority"), VALID_PRIORITIES, "standard")
    category = _validate(data.get("category"), VALID_CATEGORIES, "general")
    sentiment = _validate(data.get("sentiment"), VALID_SENTIMENTS, "neutral")
    summary = (data.get("summary") or "No summary available.").strip()

    return Classification(
        priority=priority,
        category=category,
        summary=summary,
        sentiment=sentiment,
    )


def _extract(pattern: str, text: str) -> str:
    """Pull the first capture group from text, or empty string if no match."""
    match = re.search(pattern, text)
    return match.group(1) if match else ""


def _validate(value, allowed: set, default: str) -> str:
    """
    Return value if it's in the allowed set, otherwise the default.

    An unexpected value means the model drifted or the parse failed. Defaulting
    to the middle option keeps a bad classification from silently suppressing a
    real ticket or from crying wolf.
    """
    if isinstance(value, str) and value.lower() in allowed:
        return value.lower()
    return default


def classify(email_body: str, client) -> Classification:
    """Send one email to the model and parse the response."""
    prompt = load_prompt().replace("{{EMAIL_BODY}}", email_body)

    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
    )

    return parse_classification(response.choices[0].message.content)


def build_slack_message(ticket: Ticket) -> dict:
    """
    Build the Slack payload for an urgent ticket.

    Mirrors the Zapier message template in slack-alert.md. The summary is the
    payload's reason for existing -- a subject line of "Question" tells the
    operator nothing about whether to drop what they're doing.
    """
    text = (
        ":rotating_light: *Urgent support ticket*\n\n"
        f"*From:* {ticket.sender}\n"
        f"*Subject:* {ticket.subject}\n\n"
        f"*Summary:* {ticket.summary}\n"
        f"*Category:* {ticket.category}\n"
        f"*Sentiment:* {ticket.sentiment}"
    )
    return {"text": text}


def send_slack_alert(ticket: Ticket, webhook_url: str) -> bool:
    """
    Post an urgent ticket to Slack. Returns True on success.

    Alert failures never stop the run -- the log write is the durable record
    and matters more than any single notification.
    """
    import requests

    try:
        response = requests.post(
            webhook_url,
            json=build_slack_message(ticket),
            timeout=10,
        )
        response.raise_for_status()
        return True
    except Exception as exc:
        print(f"  ! Slack alert failed: {exc}", file=sys.stderr)
        return False


def route(ticket: Ticket, webhook_url: str | None, dry_run: bool) -> None:
    """
    Route a classified ticket by priority.

    The Python equivalent of the Zapier Paths step. Only urgent tickets alert;
    three priority tiers exist so that two of them can stay quiet.
    """
    if ticket.priority != "urgent":
        return

    if dry_run or not webhook_url:
        print("  [urgent] Slack alert (not sent -- dry run or no webhook):")
        print("  " + build_slack_message(ticket)["text"].replace("\n", "\n  "))
        return

    if send_slack_alert(ticket, webhook_url):
        print("  [urgent] Slack alert sent")


def process(input_path: Path, output_path: Path, dry_run: bool) -> None:
    """Classify every email in the input CSV and write the ticket log."""
    webhook_url = os.environ.get("SLACK_WEBHOOK_URL")

    client = None
    if not dry_run:
        try:
            from openai import OpenAI
        except ImportError:
            sys.exit("openai package not installed. Run: pip install openai")

        if not os.environ.get("OPENAI_API_KEY"):
            sys.exit("OPENAI_API_KEY not set.")

        client = OpenAI()

    with open(input_path, newline="", encoding="utf-8") as f:
        emails = list(csv.DictReader(f))

    tickets: list[Ticket] = []

    for i, email in enumerate(emails, start=1):
        subject = email.get("subject", "")
        print(f"[{i}/{len(emails)}] {subject}")

        if dry_run:
            # Use the expected values from the sample file so the routing and
            # alerting logic can be exercised without any API calls.
            result = Classification(
                priority=email.get("expected_priority", "standard"),
                category=email.get("expected_category", "general"),
                summary=email.get("body", "")[:100],
                sentiment=email.get("expected_sentiment", "neutral"),
            )
        else:
            result = classify(email.get("body", ""), client)

        ticket = Ticket(
            timestamp=datetime.now().isoformat(timespec="seconds"),
            sender=email.get("from", ""),
            subject=subject,
            priority=result.priority,
            category=result.category,
            summary=result.summary,
            sentiment=result.sentiment,
        )

        print(f"  -> {ticket.priority} / {ticket.category} / {ticket.sentiment}")

        route(ticket, webhook_url, dry_run)
        tickets.append(ticket)

    write_log(tickets, output_path)
    print_summary(tickets, output_path)


def write_log(tickets: list[Ticket], output_path: Path) -> None:
    """Append tickets to the CSV log, writing a header if the file is new."""
    file_exists = output_path.exists()

    with open(output_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        if not file_exists:
            writer.writeheader()
        for ticket in tickets:
            writer.writerow(asdict(ticket))


def print_summary(tickets: list[Ticket], output_path: Path) -> None:
    """Print a priority breakdown after the run."""
    counts: dict[str, int] = {}
    for ticket in tickets:
        counts[ticket.priority] = counts.get(ticket.priority, 0) + 1

    print(f"\nProcessed {len(tickets)} tickets -> {output_path}")
    for priority in ("urgent", "standard", "low"):
        if priority in counts:
            print(f"  {priority:9} {counts[priority]}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Classify support emails and log them."
    )
    parser.add_argument(
        "--input",
        type=Path,
        required=True,
        help="CSV of emails with 'from', 'subject', and 'body' columns",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("tickets.csv"),
        help="CSV to append classified tickets to (default: tickets.csv)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Skip API calls and use expected values from the input file",
    )
    args = parser.parse_args()

    if not args.input.exists():
        sys.exit(f"Input file not found: {args.input}")

    process(args.input, args.output, args.dry_run)


if __name__ == "__main__":
    main()
