import os
import hashlib
import imaplib
import email
from email.header import decode_header
from email.message import Message
from datetime import datetime, timedelta
from src.config import EMAIL_USER, EMAIL_PASS, MAX_BODY_CHARS, MAX_EMAILS_PER_RUN, HISTORY_FILE


def load_processed_hashes() -> set[str]:
    if not os.path.exists(HISTORY_FILE):
        return set()
    with open(HISTORY_FILE, "r", encoding="utf-8") as file:
        return {line.strip() for line in file if line.strip()}


def save_processed_hash(email_hash: str) -> None:
    with open(HISTORY_FILE, "a", encoding="utf-8") as file:
        file.write(f"{email_hash}\n")


def _decode_mime(raw_header: str | None) -> str:
    if not raw_header:
        return ""
    fragments = []
    for content, encoding in decode_header(raw_header):
        if isinstance(content, bytes):
            fragments.append(content.decode(encoding or "utf-8", errors="ignore"))
        else:
            fragments.append(content)
    return "".join(fragments)


def _extract_body(message: Message) -> str:
    raw_text = ""
    if message.is_multipart():
        for part in message.walk():
            if part.get_content_type() == "text/plain" and "attachment" not in str(part.get("Content-Disposition")):
                payload = part.get_payload(decode=True)
                if payload:
                    raw_text = payload.decode("utf-8", errors="ignore")
                    break
    else:
        payload = message.get_payload(decode=True)
        if payload:
            raw_text = payload.decode("utf-8", errors="ignore")

    clean_lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
    return " ".join(clean_lines)[:MAX_BODY_CHARS]


def fetch_recent_emails() -> list[dict]:
    """Busca e-mails não lidos dos últimos 2 dias sem marcá-los como lidos."""
    imap_conn = imaplib.IMAP4_SSL("imap.gmail.com", timeout=20)
    try:
        imap_conn.login(EMAIL_USER, EMAIL_PASS)
        imap_conn.select("inbox")

        since_date = (datetime.now() - timedelta(days=2)).strftime("%d-%b-%Y")
        _, search_data = imap_conn.search(None, f'(UNSEEN SINCE "{since_date}")')

        email_ids = search_data[0].split()
        if not email_ids:
            return []

        results = []
        for email_uid in email_ids[-MAX_EMAILS_PER_RUN:]:
            _, raw_fetch = imap_conn.fetch(email_uid, "(BODY.PEEK[])")
            message = email.message_from_bytes(raw_fetch[0][1])

            sender = _decode_mime(message.get("From"))
            subject = _decode_mime(message.get("Subject"))
            msg_id = message.get("Message-ID") or f"{sender}-{subject}-{message.get('Date', '')}"
            email_hash = hashlib.sha256(msg_id.encode("utf-8", errors="ignore")).hexdigest()

            results.append({
                "hash": email_hash,
                "sender": sender,
                "subject": subject,
                "body": _extract_body(message),
            })
        return results
    finally:
        try:
            imap_conn.logout()
        except Exception:
            pass