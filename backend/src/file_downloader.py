from __future__ import annotations

import hashlib
import logging
import os
import re
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

import requests

logger = logging.getLogger(__name__)

ALLOWED_HOST = "www.tgos.tw"
ALLOWED_PATH_PREFIX = "/TGOS/VirtualDir/AddrBatchQuery/"
ENCODINGS = ("utf-8-sig", "utf-8", "cp950", "big5")


@dataclass
class DownloadResult:
    success: bool
    status: str  # downloaded / expired / invalid_content / failed
    saved_path: Optional[Path] = None
    http_status: Optional[int] = None
    sha256: Optional[str] = None
    byte_size: int = 0
    error_message: Optional[str] = None


def is_allowed_url(url: str) -> bool:
    try:
        p = urlparse(url)
    except ValueError:
        return False
    return (
        p.scheme in {"http", "https"}
        and (p.hostname or "").lower() == ALLOWED_HOST
        and p.path.startswith(ALLOWED_PATH_PREFIX)
    )


def safe_filename(name: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip(" .")
    return cleaned or "download.csv"


def build_save_path(downloads_dir: Path, job_id: str, filename: str, now: Optional[datetime] = None) -> Path:
    now = now or datetime.now()
    base = f"{now:%Y%m%d_%H%M%S}_{safe_filename(job_id)[:16]}_{safe_filename(filename)}"
    candidate = downloads_dir / base
    if not candidate.exists():
        return candidate
    stem, suffix = candidate.stem, candidate.suffix
    i = 1
    while True:
        candidate = downloads_dir / f"{stem}_{i}{suffix}"
        if not candidate.exists():
            return candidate
        i += 1


def validate_csv_payload(content: bytes, content_type: str = "") -> Optional[str]:
    """回傳錯誤訊息；None 代表內容合法。"""
    if not content or not content.strip():
        return "下載內容為空"
    if "text/html" in (content_type or "").lower():
        return "回傳內容為 HTML 頁面（非 CSV）"
    head = content.lstrip(b"\xef\xbb\xbf").lstrip()[:64].lower()
    if head.startswith(b"<html") or head.startswith(b"<!doctype"):
        return "回傳內容為 HTML 頁面（非 CSV）"
    for enc in ENCODINGS:
        try:
            text = content.decode(enc)
        except UnicodeDecodeError:
            continue
        first = text.lstrip("\ufeff").splitlines()[0] if text.strip() else ""
        cols = [c.strip() for c in first.split(",")]
        if "id" in cols and "Address" in cols:
            return None
        return f"CSV 標題列不符（需包含 id、Address）：{first[:80]}"
    return "無法判斷 CSV 編碼"


def download_csv(
    url: str,
    downloads_dir: Path,
    job_id: str,
    filename: str,
    timeout: int = 30,
    max_retries: int = 3,
    session: Optional[requests.Session] = None,
    now: Optional[datetime] = None,
    sleep=time.sleep,
) -> DownloadResult:
    if not is_allowed_url(url):
        return DownloadResult(False, "failed", error_message=f"不允許的下載網址：{url}")

    sess = session or requests.Session()
    last_error = ""
    http_status: Optional[int] = None
    attempts = max(1, max_retries)
    for attempt in range(1, attempts + 1):
        try:
            resp = sess.get(url, timeout=timeout)
            http_status = resp.status_code
            if resp.status_code in (404, 410):
                return DownloadResult(False, "expired", http_status=resp.status_code,
                                      error_message="連結已失效或檔案已被 TGOS 刪除")
            if resp.status_code >= 500:
                last_error = f"HTTP {resp.status_code}"
            elif resp.status_code != 200:
                return DownloadResult(False, "failed", http_status=resp.status_code,
                                      error_message=f"HTTP {resp.status_code}")
            else:
                content = resp.content
                err = validate_csv_payload(content, resp.headers.get("Content-Type", ""))
                if err:
                    return DownloadResult(False, "invalid_content", http_status=200, error_message=err)
                downloads_dir.mkdir(parents=True, exist_ok=True)
                path = build_save_path(downloads_dir, job_id, filename, now)
                tmp = path.with_suffix(path.suffix + ".tmp")
                tmp.write_bytes(content)
                os.replace(tmp, path)
                return DownloadResult(
                    True, "downloaded", saved_path=path, http_status=200,
                    sha256=hashlib.sha256(content).hexdigest(), byte_size=len(content),
                )
        except requests.RequestException as e:
            last_error = f"{type(e).__name__}: {e}"
        if attempt < attempts:
            sleep(2 ** (attempt - 1))
    return DownloadResult(False, "failed", http_status=http_status, error_message=last_error or "下載失敗")
