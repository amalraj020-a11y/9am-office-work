"""Send verified Amala outreach through Gmail from a headless runner."""

from __future__ import annotations

import imaplib
import hashlib
import json
import os
import re
import smtplib
import ssl
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from email import message_from_bytes
from email.header import decode_header, make_header
from email.message import EmailMessage
from email.policy import default
from email.utils import parseaddr
from pathlib import Path
from zoneinfo import ZoneInfo


ROOT = Path(__file__).resolve().parents[2]
SLOT = re.sub(r"[^a-zA-Z0-9_-]", "-", os.getenv("AMALA_SLOT", "manual"))
def scheduled_day() -> str:
    now = datetime.now(ZoneInfo("Asia/Kolkata"))
    schedule = os.getenv("AMALA_SCHEDULE", "").strip()
    hour = {"30 3 * * *": 9, "30 15 * * *": 21}.get(schedule)
    if hour is not None and now.hour < hour:
        now -= timedelta(days=1)
    return now.strftime("%Y-%m-%d")


DAY = scheduled_day()
RUN_ID = f"{DAY}-{SLOT}"
RUN_DIR = ROOT / "runs" / RUN_ID
REPORT_PATH = RUN_DIR / "report.md"
DELIVERY_PATH = RUN_DIR / "delivery.json"
RUN_LOG_PATH = ROOT / "run-log.jsonl"
REPLY_STATE_PATH = ROOT / "reply-notifications.json"
REPORT_RECIPIENT = "rajasaranyat1@gmail.com"
# Off: 2am-office-work sends one 1 AM email covering every office. Client-reply alerts below are still sent.
OWNER_RUN_EMAILS = False
CLIENT_REPLY_RECIPIENT = "rajasaranyaraj20@gmail.com"

# Exact pairs manually verified from the businesses' public official pages on
# 2026-11-14. This is intentionally narrow: a changed URL or address blocks
# delivery until it is reviewed again.
VERIFIED_RECIPIENTS = {
    ("https://www.mobilemistri.com/", "info@mobilemistri.com"),
    ("https://vivalaundry.in/", "hello@vivalaundry.in"),
    ("https://easylaundry.in/", "support@easylaundry.in"),
    ("https://www.mykhana.in/", "sales@mykhana.in"),
    ("https://shuchilaundry.com/", "info@shuchilaundry.com"),
    ("https://gocaters.in/", "admin@gocaters.in"),
}
ROLE_MAILBOXES = {"info", "sales", "hello", "contact", "business", "enquiries", "inquiries", "inquiry", "support", "office", "marketing", "admin"}


def report_field(report: str, label: str) -> str:
    match = re.search(rf"^- {re.escape(label)}:\s*(.+)$", report, re.MULTILINE)
    if not match:
        raise ValueError(f"Missing report field: {label}")
    return match.group(1).strip()


def draft_parts(report: str) -> tuple[str, str]:
    try:
        heading = "## Initial outreach message" if "## Initial outreach message" in report else "## Draft email"
        section = report.split(heading, 1)[1].split("## Test output", 1)[0].strip()
    except IndexError as error:
        raise ValueError("The outreach message could not be parsed") from error
    lines = section.splitlines()
    if not lines or not lines[0].startswith("Subject:"):
        raise ValueError("The outreach message could not be parsed")
    subject = lines[0].removeprefix("Subject:").strip()
    body = "\n".join(lines[1:]).strip()
    if not subject or not body:
        raise ValueError("The outreach message is incomplete")
    return subject, body


def select_all_mail(imap: imaplib.IMAP4_SSL) -> None:
    status, folders = imap.list()
    if status != "OK":
        raise RuntimeError("Unable to list Gmail folders")
    all_mail = None
    for raw in folders or []:
        decoded = raw.decode("utf-8", errors="replace")
        if "\\All" in decoded:
            all_mail = decoded.rsplit(' "', 1)[-1].strip('"')
            break
    status, _ = imap.select(f'"{all_mail or "[Gmail]/All Mail"}"', readonly=True)
    if status != "OK":
        raise RuntimeError("Unable to open Gmail All Mail for verification")


def connect_imap(address: str, password: str) -> imaplib.IMAP4_SSL:
    imap = imaplib.IMAP4_SSL("imap.gmail.com", 993, ssl_context=ssl.create_default_context())
    imap.login(address, password)
    select_all_mail(imap)
    return imap


def gmail_query(imap: imaplib.IMAP4_SSL, query: str) -> list[bytes]:
    escaped = query.replace("\\", "\\\\").replace('"', '\\"')
    status, data = imap.uid("SEARCH", None, "X-GM-RAW", f'"{escaped}"')
    if status != "OK":
        raise RuntimeError(f"Gmail search failed: {status}")
    return (data[0] or b"").split()


def subject_query(subject: str) -> str:
    """Gmail search term for a subject. imaplib only sends ASCII, so a subject with e.g. a long dash is matched by its ASCII words."""
    if subject.isascii():
        return f'subject:"{subject}"'
    words = [re.sub(r"[^\w.-]", "", word) for word in subject.split() if word.isascii()]
    return "subject:(" + " ".join(word for word in words if word) + ")"


def duplicate_exists(address: str, password: str, recipient: str, subject: str) -> bool:
    with connect_imap(address, password) as imap:
        return bool(gmail_query(
            imap,
            f'(in:sent OR in:drafts) to:{recipient} {subject_query(subject)}',
        ))


def sent_exists(address: str, password: str, recipient: str, subject: str) -> bool:
    with connect_imap(address, password) as imap:
        return bool(gmail_query(imap, f'in:sent to:{recipient} {subject_query(subject)}'))


def send(address: str, password: str, recipient: str, subject: str, body: str) -> None:
    message = EmailMessage()
    message["From"] = address
    message["To"] = recipient
    message["Subject"] = subject
    message.set_content(body)
    with smtplib.SMTP_SSL(
        "smtp.gmail.com", 465, context=ssl.create_default_context(), timeout=30
    ) as smtp:
        smtp.login(address, password)
        smtp.send_message(message)


def verified_outreach_contacts() -> set[str]:
    contacts: set[str] = set()
    for delivery_path in (ROOT / "runs").glob("*/delivery.json"):
        try:
            delivery = json.loads(delivery_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        recipient = str(delivery.get("recipient", "")).strip().lower()
        if delivery.get("outreach") == "SENT_VERIFIED" and re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", recipient):
            contacts.add(recipient)
    return contacts


def decoded_header(value: str | None) -> str:
    if not value:
        return "(no subject)"
    return str(make_header(decode_header(value)))


def plain_text(message) -> str:
    chunks = []
    parts = message.walk() if message.is_multipart() else [message]
    for part in parts:
        if part.get_content_type() != "text/plain" or part.get_content_disposition() == "attachment":
            continue
        try:
            chunks.append(part.get_content())
        except (LookupError, UnicodeError):
            payload = part.get_payload(decode=True) or b""
            chunks.append(payload.decode("utf-8", errors="replace"))
    return "\n".join(chunks).strip() or "(No plain-text body was available.)"


def notify_client_replies(address: str, password: str) -> int:
    contacts = sorted(verified_outreach_contacts())[:500]
    if not contacts:
        if not REPLY_STATE_PATH.exists():
            REPLY_STATE_PATH.write_text('{"notifiedMessageIds": [], "optedOutEmails": []}\n', encoding="utf-8")
        return 0
    try:
        state = json.loads(REPLY_STATE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        state = {"notifiedMessageIds": []}
    notified = set(state.get("notifiedMessageIds", []))
    opted_out = set(state.get("optedOutEmails", []))
    query = "in:inbox {" + " ".join(f"from:{contact}" for contact in contacts) + "}"
    sent_count = 0
    with connect_imap(address, password) as imap:
        for uid in gmail_query(imap, query):
            status, fetched = imap.uid("FETCH", uid, "(RFC822)")
            if status != "OK" or not fetched or not isinstance(fetched[0], tuple):
                continue
            raw = fetched[0][1]
            message = message_from_bytes(raw, policy=default)
            message_id = str(message.get("Message-ID", "")).strip()
            sender = parseaddr(str(message.get("From", "")))[1].lower()
            if sender not in contacts:
                continue
            subject = decoded_header(message.get("Subject"))
            body_text = plain_text(message)
            if re.search(r"\b(unsubscribe|opt\s*out|remove me|stop|do not contact|don't contact)\b", body_text, re.IGNORECASE):
                opted_out.add(sender)
            if not message_id or message_id in notified:
                continue
            digest = hashlib.sha256(message_id.encode("utf-8")).hexdigest()[:12]
            alert_subject = f"Amala client reply: {subject[:100]} [{digest}]"
            body = (
                "A previously contacted business has replied to Amala's outreach. "
                "The reply is included for your review; Amala has not responded to the client.\n\n"
                f"From: {sender}\nSubject: {subject}\nMessage-ID: {message_id}\n\n"
                f"{body_text[:6000]}"
            )
            if not sent_exists(address, password, CLIENT_REPLY_RECIPIENT, alert_subject):
                send(address, password, CLIENT_REPLY_RECIPIENT, alert_subject, body)
                verify_sent(address, password, CLIENT_REPLY_RECIPIENT, alert_subject)
            notified.add(message_id)
            sent_count += 1
    state["notifiedMessageIds"] = sorted(notified)
    state["optedOutEmails"] = sorted(opted_out)
    REPLY_STATE_PATH.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    return sent_count


def verify_sent(address: str, password: str, recipient: str, subject: str) -> None:
    for _ in range(6):
        if sent_exists(address, password, recipient, subject):
            return
        time.sleep(5)
    raise RuntimeError("Gmail accepted the message but it was not verified in Sent")


def save_result(result: dict) -> None:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    DELIVERY_PATH.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    with RUN_LOG_PATH.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps({"runId": RUN_ID, "gmailDelivery": result["status"]}) + "\n")


def recipient_is_public(official_source: str, recipient: str, saved_evidence: str) -> bool:
    if recipient.partition("@")[0].lower() not in ROLE_MAILBOXES:
        return False
    if (official_source, recipient) in VERIFIED_RECIPIENTS:
        return True
    if recipient in saved_evidence.lower():
        return True
    parsed = urllib.parse.urlparse(official_source)
    if parsed.scheme != "https" or not parsed.hostname:
        raise ValueError("Official source must be a valid HTTPS URL")
    request = urllib.request.Request(
        official_source,
        headers={"User-Agent": "AmalaBusinessResearch/2.0 (+recipient-verification)"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        page = response.read(2_000_000).decode("utf-8", errors="replace")
    return recipient in page.lower()


def main() -> None:
    if DELIVERY_PATH.exists():
        try:
            previous = json.loads(DELIVERY_PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            previous = {}
        if previous.get("status") == "PASS":
            print(f"Gmail delivery already recorded for {RUN_ID}; skipping duplicate work")
            return
    if not REPORT_PATH.exists():
        raise FileNotFoundError(f"Report does not exist: {REPORT_PATH}")

    address = os.getenv("GMAIL_ADDRESS", "").strip().lower()
    # Drop every kind of whitespace: a pasted app password often carries a trailing
    # newline, which makes Gmail reject the IMAP LOGIN with "Failed to parse your command".
    password = "".join(os.getenv("GMAIL_APP_PASSWORD", "").split())
    if password and not (len(password) == 16 and password.isalpha() and password.isascii()):
        print("Warning: GMAIL_APP_PASSWORD does not look like a 16-letter Google app password")
    if address != "amalaraj020@gmail.com" or not password:
        save_result({
            "status": "BLOCKED",
            "reason": "Cloud Gmail credentials are not configured for amalaraj020@gmail.com",
        })
        print("Gmail delivery BLOCKED: cloud credentials are not configured")
        return

    report = REPORT_PATH.read_text(encoding="utf-8")
    if "- Status: NO_NEW_VERIFIED_BUSINESS" in report:
        try:
            reply_alerts = notify_client_replies(address, password)
            reply_status = "PASS"
        except Exception as error:
            reply_alerts = 0
            reply_status = f"FAIL: {str(error)[:200]}"
        summary_subject = f"Amala {SLOT} run — {DAY}"
        summary_body = (
            f"Amala office run {RUN_ID} completed.\n\n"
            "No new independently verified business was available, so no client email was sent.\n"
            f"Reply monitoring: {reply_status}; new reply notifications: {reply_alerts}.\n"
            "Paid API cost: ₹0.\n"
            f"Report: https://github.com/amalraj020-a11y/9am-office-work/blob/main/"
            f"runs/{RUN_ID}/report.md\n"
        )
        if not OWNER_RUN_EMAILS:
            owner_report_status = "IN_DAILY_1AM_EMAIL"
        elif not duplicate_exists(address, password, REPORT_RECIPIENT, summary_subject):
            send(address, password, REPORT_RECIPIENT, summary_subject, summary_body)
            verify_sent(address, password, REPORT_RECIPIENT, summary_subject)
            owner_report_status = "SENT_VERIFIED"
        else:
            owner_report_status = "SKIPPED_DUPLICATE"
        if reply_status != "PASS" and "Reply monitoring status:" not in report:
            report += f"\nReply monitoring status: {reply_status}\n"
            REPORT_PATH.write_text(report, encoding="utf-8")
        save_result({
            "status": "NO_NEW_VERIFIED_BUSINESS",
            "outreach": "NOT_SENT",
            "reason": "No new independently verified business remained; repeat outreach was blocked.",
            "ownerReport": owner_report_status,
            "ownerReportRecipient": REPORT_RECIPIENT,
            "clientReplyNotifications": reply_alerts,
            "clientReplyRecipient": CLIENT_REPLY_RECIPIENT,
            "replyMonitoring": reply_status,
        })
        print(f"Gmail delivery: no new prospect; client email not sent; ownerReport={owner_report_status}; replyMonitoring={reply_status}")
        return
    business = report_field(report, "Business")
    official_source = report_field(report, "Official source")
    recipient = report_field(report, "Public email").lower()
    model = report_field(report, "Model")
    tests = report_field(report, "Tests")
    cost = report_field(report, "Actual paid API cost")
    subject, body = draft_parts(report)

    evidence = (RUN_DIR / "official-site-evidence.txt").read_text(encoding="utf-8")
    recipient_verified = bool(
        re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", recipient)
        and recipient_is_public(official_source, recipient, evidence)
    )

    try:
        reply_alerts = notify_client_replies(address, password)
        reply_status = "PASS"
    except Exception as error:
        reply_alerts = 0
        reply_status = f"FAIL: {str(error)[:200]}"
    try:
        reply_state = json.loads(REPLY_STATE_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        reply_state = {}
    opted_out = recipient in set(reply_state.get("optedOutEmails", []))
    duplicate = duplicate_exists(address, password, recipient, subject) if recipient_verified else False
    if not recipient_verified:
        outreach_status = "SKIPPED_UNVERIFIED_OR_NON_ROLE_CONTACT"
    elif opted_out:
        outreach_status = "SKIPPED_OPTOUT"
    elif duplicate:
        outreach_status = "SKIPPED_DUPLICATE"
    else:
        send(address, password, recipient, subject, body)
        verify_sent(address, password, recipient, subject)
        outreach_status = "SENT_VERIFIED"

    summary_subject = f"Amala {SLOT} run — {DAY}"
    summary_body = (
        f"Amala office run {RUN_ID} completed.\n\n"
        f"Business: {business}\nOfficial source: {official_source}\n"
        f"Model: {model}\nTests: {tests}\nOutreach: {outreach_status}\n"
        f"Reply monitoring: {reply_status}; new notifications: {reply_alerts}\n"
        f"Actual paid API cost: {cost}\n"
        f"Report: https://github.com/amalraj020-a11y/9am-office-work/blob/main/"
        f"runs/{RUN_ID}/report.md\n"
    )
    if not OWNER_RUN_EMAILS:
        owner_report_status = "IN_DAILY_1AM_EMAIL"
    elif not duplicate_exists(address, password, REPORT_RECIPIENT, summary_subject):
        send(address, password, REPORT_RECIPIENT, summary_subject, summary_body)
        verify_sent(address, password, REPORT_RECIPIENT, summary_subject)
        owner_report_status = "SENT_VERIFIED"
    else:
        owner_report_status = "SKIPPED_DUPLICATE"

    report_text = re.sub(
        r"^- Outreach: .*?$",
        f"- Outreach: {outreach_status}" + (f" to {recipient}" if recipient_verified else ""),
        report,
        count=1,
        flags=re.MULTILINE,
    )
    report_text = report_text.replace("## Draft email", "## Initial outreach message")
    if reply_status != "PASS":
        report_text += f"\n\nReply monitoring status: {reply_status}\n"
    REPORT_PATH.write_text(report_text, encoding="utf-8")

    save_result({
        "status": "PASS",
        "account": address,
        "recipient": recipient,
        "recipientEvidence": "official-site-evidence.txt",
        "duplicateCheck": "CLEAR" if not duplicate else "MATCHED",
        "outreach": outreach_status,
        "ownerReport": owner_report_status,
        "ownerReportRecipient": REPORT_RECIPIENT,
        "clientReplyNotifications": reply_alerts,
        "clientReplyRecipient": CLIENT_REPLY_RECIPIENT,
        "replyMonitoring": reply_status,
        "costInr": 0,
    })
    print(f"Gmail delivery PASS: outreach={outreach_status}; ownerReport={owner_report_status}")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        save_result({"status": "FAIL", "reason": str(error)})
        raise
