from __future__ import annotations

import email
import html
import re
from dataclasses import dataclass
from email import policy
from html.parser import HTMLParser
from typing import Optional

from .gmail_client import extract_bodies

TGOS_URL_RE = re.compile(
    r"https?://www\.tgos\.tw/TGOS/VirtualDir/AddrBatchQuery/"
    r"(?P<job_id>[A-Za-z0-9_-]+)/(?P<filename>[^/\s\"'<>]+\.csv)",
    re.IGNORECASE,
)
EXPIRY_RE = re.compile(r"一週後\s*[（(]\s*(\d{4})[/-](\d{1,2})[/-](\d{1,2})\s*[）)]")


@dataclass
class TgosLinkInfo:
    url: str
    job_id: str
    filename: str
    expires_at: Optional[str] = None


class _HrefParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.hrefs: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            for k, v in attrs:
                if k.lower() == "href" and v:
                    self.hrefs.append(html.unescape(v))


def extract_expiry(text: str) -> Optional[str]:
    m = EXPIRY_RE.search(text)
    if not m:
        return None
    y, mo, d = (int(g) for g in m.groups())
    return f"{y:04d}-{mo:02d}-{d:02d}"


def extract_tgos_links(text_body: str, html_body: str = "") -> list[TgosLinkInfo]:
    candidates: list[str] = []
    candidates.extend(m.group(0) for m in TGOS_URL_RE.finditer(text_body or ""))
    if html_body:
        parser = _HrefParser()
        try:
            parser.feed(html_body)
        except Exception:  # noqa: BLE001
            pass
        for href in parser.hrefs:
            m = TGOS_URL_RE.search(href)
            if m:
                candidates.append(m.group(0))
        unescaped = html.unescape(html_body)
        candidates.extend(m.group(0) for m in TGOS_URL_RE.finditer(unescaped))

    expiry = extract_expiry(text_body or "") or extract_expiry(html.unescape(html_body or ""))

    links: list[TgosLinkInfo] = []
    seen: set[str] = set()
    for url in candidates:
        if url in seen:
            continue
        seen.add(url)
        m = TGOS_URL_RE.fullmatch(url)
        if not m:
            continue
        links.append(
            TgosLinkInfo(url=url, job_id=m.group("job_id"), filename=m.group("filename"), expires_at=expiry)
        )
    return links


def extract_from_eml_bytes(raw_bytes: bytes) -> tuple[str, str, list[TgosLinkInfo]]:
    msg = email.message_from_bytes(raw_bytes, policy=policy.default)
    text_body, html_body = extract_bodies(msg)
    return text_body, html_body, extract_tgos_links(text_body, html_body)
