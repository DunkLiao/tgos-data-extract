from __future__ import annotations

import email
import imaplib
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from email import policy
from email.message import Message
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Optional

from .config import Settings

logger = logging.getLogger(__name__)

# 不可使用 strftime("%b")：在 zh-TW Windows 會產生中文月份，導致 IMAP 查詢失敗
ENGLISH_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


@dataclass
class EmailEnvelope:
    uid: str
    message_id: str
    sender: str
    subject: str
    date_raw: str
    date_iso: str


@dataclass
class FetchedEmail:
    envelope: EmailEnvelope
    raw_bytes: bytes
    text_body: str
    html_body: str


def imap_date(dt: datetime) -> str:
    return f"{dt.day:02d}-{ENGLISH_MONTHS[dt.month - 1]}-{dt.year}"


def decode_payload(part: Message) -> str:
    payload = part.get_payload(decode=True)
    if payload is None:
        return ""
    charsets = []
    declared = part.get_content_charset()
    if declared:
        charsets.append(declared)
    charsets.extend(["utf-8", "cp950", "big5"])
    for cs in charsets:
        try:
            return payload.decode(cs)
        except (UnicodeDecodeError, LookupError):
            continue
    return payload.decode("utf-8", errors="replace")


def extract_bodies(msg: Message) -> tuple[str, str]:
    text_parts: list[str] = []
    html_parts: list[str] = []
    for part in msg.walk():
        if part.is_multipart():
            continue
        if part.get_content_disposition() == "attachment":
            continue
        ctype = part.get_content_type()
        if ctype == "text/plain":
            text_parts.append(decode_payload(part))
        elif ctype == "text/html":
            html_parts.append(decode_payload(part))
    return "\n".join(text_parts), "\n".join(html_parts)


def _header_str(msg: Message, name: str) -> str:
    value = msg.get(name)
    return str(value).strip() if value is not None else ""


def parse_envelope(uid: str, header_bytes: bytes) -> EmailEnvelope:
    msg = email.message_from_bytes(header_bytes, policy=policy.default)
    date_raw = _header_str(msg, "Date")
    date_iso = ""
    if date_raw:
        try:
            date_iso = parsedate_to_datetime(date_raw).isoformat()
        except (TypeError, ValueError):
            date_iso = ""
    return EmailEnvelope(
        uid=uid,
        message_id=_header_str(msg, "Message-ID") or f"uid:{uid}",
        sender=_header_str(msg, "From"),
        subject=" ".join(_header_str(msg, "Subject").split()),
        date_raw=date_raw,
        date_iso=date_iso,
    )


def _extract_literal(fetch_data: list) -> bytes:
    for item in fetch_data:
        if isinstance(item, tuple) and len(item) >= 2 and isinstance(item[1], (bytes, bytearray)):
            return bytes(item[1])
    return b""


class GmailImapClient:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.conn: Optional[imaplib.IMAP4_SSL] = None

    def __enter__(self) -> "GmailImapClient":
        self.connect()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def connect(self) -> None:
        s = self.settings
        self.conn = imaplib.IMAP4_SSL(s.imap_host, s.imap_port)
        self.conn.login(s.gmail_email, s.gmail_app_password)

    def close(self) -> None:
        if self.conn is None:
            return
        try:
            self.conn.logout()
        except Exception:  # noqa: BLE001
            pass
        self.conn = None

    def _select(self, readonly: bool) -> None:
        assert self.conn is not None
        typ, data = self.conn.select(f'"{self.settings.mailbox}"', readonly=readonly)
        if typ != "OK":
            raise RuntimeError(f"無法開啟信箱 {self.settings.mailbox}: {data}")

    def build_search_criteria(self, now: Optional[datetime] = None) -> list[str]:
        s = self.settings
        now = now or datetime.now()
        criteria: list[str] = []
        from_addr = s.search_from.strip()
        if from_addr and from_addr.isascii():
            criteria += ["FROM", f'"{from_addr}"']
        since = now - timedelta(days=max(s.lookback_days, 0))
        criteria += ["SINCE", f'"{imap_date(since)}"']
        if s.only_unseen:
            criteria.append("UNSEEN")
        return criteria

    def search_envelopes(self, now: Optional[datetime] = None) -> list[EmailEnvelope]:
        """搜尋符合條件的信件（只做 ASCII 條件，主旨於 Python 端過濾）。"""
        assert self.conn is not None
        self._select(readonly=True)
        typ, data = self.conn.uid("SEARCH", None, *self.build_search_criteria(now))
        if typ != "OK":
            raise RuntimeError(f"IMAP 搜尋失敗: {data}")
        uids = (data[0] or b"").split()
        results: list[EmailEnvelope] = []
        keyword = self.settings.subject_keyword.strip()
        from_filter = self.settings.search_from.strip().lower()
        for uid_b in uids:
            uid = uid_b.decode()
            typ, fdata = self.conn.uid(
                "FETCH", uid, "(BODY.PEEK[HEADER.FIELDS (SUBJECT FROM DATE MESSAGE-ID)])"
            )
            if typ != "OK":
                continue
            env = parse_envelope(uid, _extract_literal(fdata))
            if from_filter and from_filter not in env.sender.lower():
                continue
            if keyword and keyword not in env.subject:
                continue
            results.append(env)
        return results

    def fetch_email(self, envelope: EmailEnvelope) -> FetchedEmail:
        assert self.conn is not None
        typ, fdata = self.conn.uid("FETCH", envelope.uid, "(BODY.PEEK[])")
        if typ != "OK":
            raise RuntimeError(f"下載信件失敗 uid={envelope.uid}: {fdata}")
        raw = _extract_literal(fdata)
        msg = email.message_from_bytes(raw, policy=policy.default)
        text_body, html_body = extract_bodies(msg)
        return FetchedEmail(envelope=envelope, raw_bytes=raw, text_body=text_body, html_body=html_body)

    def save_raw(self, fetched: FetchedEmail, dest_dir: Path, base_name: str) -> Path:
        dest_dir.mkdir(parents=True, exist_ok=True)
        eml_path = dest_dir / f"{base_name}.eml"
        eml_path.write_bytes(fetched.raw_bytes)
        return eml_path

    def mark_as_read(self, uid: str) -> None:
        assert self.conn is not None
        self._select(readonly=False)
        self.conn.uid("STORE", uid, "+FLAGS", r"(\Seen)")
