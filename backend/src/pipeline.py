from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Optional

from .access_store import AccessStore
from .config import Settings, validate_mail_settings
from .exporter import ExportPaths, export_parse_result
from .file_downloader import download_csv, safe_filename
from .gmail_client import EmailEnvelope, FetchedEmail, GmailImapClient
from .link_extractor import extract_tgos_links
from .outlook_client import OutlookMapiClient
from .sqlite_store import SqliteStore
from .state_store import StateStore
from .tgos_parser import ParseResult, parse_tgos_csv

logger = logging.getLogger(__name__)


@dataclass
class SyncReport:
    error: Optional[str] = None
    emails_found: int = 0
    emails_skipped: int = 0
    links_found: int = 0
    completed: int = 0
    expired: int = 0
    failed: int = 0
    lines: list[str] = field(default_factory=list)

    def log(self, msg: str) -> None:
        self.lines.append(msg)
        logger.info(msg)


@dataclass
class LocalParseOutcome:
    parse_result: ParseResult
    paths: ExportPaths
    batch_key: str
    sqlite_batch_id: Optional[int] = None
    access_batch_id: Optional[int] = None
    db_errors: list[str] = field(default_factory=list)

    @property
    def batch_id(self) -> Optional[int]:
        return self.sqlite_batch_id if self.sqlite_batch_id is not None else self.access_batch_id


class DbWriters:
    """同時寫入已啟用的資料庫（SQLite / Access）。Access 失敗不影響 SQLite 寫入，但會回報錯誤。"""

    def __init__(self, settings: Settings):
        self.sqlite: Optional[SqliteStore] = SqliteStore(settings.sqlite_path) if settings.sqlite_enabled else None
        self.access: Optional[AccessStore] = None
        self.init_errors: list[str] = []
        if settings.access_enabled:
            try:
                self.access = AccessStore(settings.access_path)
            except Exception as e:  # noqa: BLE001
                logger.exception("初始化 Access 失敗")
                self.init_errors.append(f"Access 初始化失敗：{e}")

    def save(self, meta: dict[str, Any], parse_result: Optional[ParseResult]
             ) -> tuple[Optional[int], Optional[int], list[str]]:
        errors = list(self.init_errors)
        sqlite_id: Optional[int] = None
        access_id: Optional[int] = None
        if self.sqlite:
            sqlite_id = self.sqlite.save_batch(meta, parse_result)
        if self.access:
            try:
                access_id = self.access.save_batch(meta, parse_result)
            except Exception as e:  # noqa: BLE001
                logger.exception("寫入 Access 失敗")
                errors.append(f"Access 寫入失敗：{e}")
        return sqlite_id, access_id, errors


@dataclass
class SyncDbReport:
    batches_synced: int = 0
    results_synced: int = 0
    candidates_synced: int = 0
    sqlite_path: Optional[Path] = None
    access_path: Optional[Path] = None
    error: Optional[str] = None


def run_sync_sqlite_to_access(settings: Settings) -> SyncDbReport:
    report = SyncDbReport(sqlite_path=settings.sqlite_path, access_path=settings.access_path)
    if not settings.sqlite_path.exists():
        report.error = f"找不到 SQLite 資料庫：{settings.sqlite_path}"
        return report
    try:
        access = AccessStore(settings.access_path)
        for meta, parse_result in SqliteStore(settings.sqlite_path).export_all_batches():
            access.save_batch(meta, parse_result)
            report.batches_synced += 1
            if parse_result:
                report.results_synced += len(parse_result.rows)
                report.candidates_synced += sum(len(r.candidates) for r in parse_result.rows)
    except Exception as e:  # noqa: BLE001
        logger.exception("同步至 Access 失敗")
        report.error = f"{type(e).__name__}: {e}"
    return report


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def run_local_parse(settings: Settings, csv_path: Path, force: bool = False) -> LocalParseOutcome:
    csv_path = Path(csv_path).resolve()
    if not csv_path.is_file():
        raise FileNotFoundError(f"找不到檔案：{csv_path}")
    sha = _sha256_file(csv_path)
    batch_key = f"local:{csv_path.stem}:{sha[:12]}"
    parse_result = parse_tgos_csv(csv_path)
    base_name = f"{csv_path.stem}_{sha[:8]}"
    metadata = {"source": "local_file", "source_path": str(csv_path), "sha256": sha,
                "processed_at": datetime.now().isoformat(timespec="seconds")}
    paths = export_parse_result(parse_result, settings.parsed_dir, base_name, metadata)
    sqlite_id, access_id, errors = DbWriters(settings).save(
        {
            "batch_key": batch_key, "downloaded_csv_path": str(csv_path),
            "parsed_csv_path": str(paths.csv_path), "parsed_json_path": str(paths.json_path),
            "summary_json_path": str(paths.summary_path), "status": "completed",
        },
        parse_result,
    )
    return LocalParseOutcome(parse_result, paths, batch_key, sqlite_id, access_id, errors)


def _save_eml(settings: Settings, fetched: FetchedEmail, links: list, client: Any = None) -> Path:
    env = fetched.envelope
    settings.emails_dir.mkdir(parents=True, exist_ok=True)
    stamp = (env.date_iso or datetime.now().isoformat())[:19].replace("-", "").replace(":", "").replace("T", "_")
    digest = hashlib.sha1(env.message_id.encode("utf-8", "replace")).hexdigest()[:10]
    base = f"{stamp}_{digest}"
    if client is not None and hasattr(client, "save_raw"):
        saved_path = client.save_raw(fetched, settings.emails_dir, base)
    else:
        saved_path = settings.emails_dir / f"{base}.eml"
        saved_path.write_bytes(fetched.raw_bytes)
    meta = {
        "source": settings.mail_source,
        "message_id": env.message_id, "uid": env.uid, "sender": env.sender, "subject": env.subject,
        "date": env.date_raw, "date_iso": env.date_iso,
        "saved_file": str(saved_path),
        "links": [{"url": l.url, "job_id": l.job_id, "filename": l.filename, "expires_at": l.expires_at}
                  for l in links],
    }
    (settings.emails_dir / f"{base}.metadata.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return saved_path


def _db_save(writers: "DbWriters", meta: dict[str, Any], parse_result: Optional[ParseResult],
             report: SyncReport) -> None:
    _, _, errors = writers.save(meta, parse_result)
    for e in errors:
        report.log(f"  [警告] {e}")


def _process_link(settings: Settings, state: StateStore, store: "DbWriters", fetched: FetchedEmail,
                  link, eml_path: Path, report: SyncReport, force: bool) -> str:
    """回傳 completed / expired / failed / skipped。"""
    env = fetched.envelope
    if not force and state.is_job_processed(link.job_id):
        report.log(f"  略過（job 已處理）：{link.job_id}")
        return "skipped"

    source = settings.mail_source or "gmail"
    batch_key = f"{source}:{env.message_id}:{link.job_id}"
    meta: dict[str, Any] = {
        "batch_key": batch_key, "gmail_uid": env.uid, "message_id": env.message_id,
        "sender": env.sender, "subject": env.subject, "email_date": env.date_iso,
        "download_url": link.url, "job_id": link.job_id, "expires_at": link.expires_at,
        "eml_path": str(eml_path),
    }

    dl = download_csv(link.url, settings.downloads_dir, link.job_id, link.filename,
                      timeout=settings.http_timeout, max_retries=settings.http_max_retries)
    if dl.status == "expired":
        report.log(f"  連結已失效：{link.url}")
        meta.update(status="expired", error_message=dl.error_message)
        _db_save(store, meta, None, report)
        state.record_job(link.job_id, "expired", url=link.url)
        return "expired"
    if not dl.success or dl.saved_path is None:
        report.log(f"  下載失敗（{dl.status}）：{dl.error_message}")
        meta.update(status="failed", error_message=dl.error_message)
        _db_save(store, meta, None, report)
        state.record_job(link.job_id, "failed", url=link.url, error=dl.error_message)
        return "failed"

    try:
        parse_result = parse_tgos_csv(dl.saved_path)
        metadata = {**{k: meta[k] for k in ("message_id", "sender", "subject", "email_date",
                                            "download_url", "job_id", "expires_at")},
                    "downloaded_csv": str(dl.saved_path), "sha256": dl.sha256,
                    "processed_at": datetime.now().isoformat(timespec="seconds")}
        paths = export_parse_result(parse_result, settings.parsed_dir, dl.saved_path.stem, metadata)
        meta.update(downloaded_csv_path=str(dl.saved_path), parsed_csv_path=str(paths.csv_path),
                    parsed_json_path=str(paths.json_path), summary_json_path=str(paths.summary_path),
                    status="completed")
        _db_save(store, meta, parse_result, report)
    except Exception as e:  # noqa: BLE001
        logger.exception("解析失敗")
        meta.update(downloaded_csv_path=str(dl.saved_path), status="failed", error_message=str(e))
        _db_save(store, meta, None, report)
        state.record_job(link.job_id, "failed", url=link.url, error=str(e))
        report.log(f"  解析失敗：{e}")
        return "failed"

    s = parse_result.summary
    state.record_job(link.job_id, "completed", url=link.url, csv=str(dl.saved_path),
                     parsed=str(paths.csv_path))
    report.log(f"  完成：{dl.saved_path.name}（總 {s.total_count}｜成功 {s.matched_count}｜"
               f"多筆 {s.multiple_count}｜找不到 {s.not_found_count}）")
    return "completed"


def _create_mail_client(settings: Settings) -> Any:
    if settings.mail_source == "outlook":
        return OutlookMapiClient(settings)
    return GmailImapClient(settings)


def run_mail_sync(
    settings: Settings,
    dry_run: bool = False,
    force: bool = False,
    client_factory: Optional[Callable[[Settings], Any]] = None,
) -> SyncReport:
    report = SyncReport()
    if client_factory is None:
        err = validate_mail_settings(settings)
        if err:
            report.error = err
            return report

    state = StateStore(settings.state_path)
    store = None if dry_run else DbWriters(settings)
    source_label = "本機 Outlook" if settings.mail_source == "outlook" else "Gmail (IMAP)"
    report.log(f"收信來源：{source_label}")

    try:
        with (client_factory or _create_mail_client)(settings) as client:
            envelopes: list[EmailEnvelope] = client.search_envelopes()
            report.emails_found = len(envelopes)
            report.log(f"找到 {len(envelopes)} 封符合條件的 TGOS 通知信")
            for env in envelopes:
                already = state.is_message_processed(env.message_id)
                report.log(f"- [{env.date_iso[:19]}] {env.subject}（uid={env.uid}）"
                           f"{' [已處理]' if already else ''}")
                if already and not force and not dry_run:
                    report.emails_skipped += 1
                    continue
                fetched = client.fetch_email(env)
                links = extract_tgos_links(fetched.text_body, fetched.html_body)
                report.links_found += len(links)
                if not links:
                    report.log("  信件內未找到 TGOS 下載連結")
                    continue
                if dry_run:
                    for l in links:
                        report.log(f"  連結：{l.url}（到期日：{l.expires_at or '未知'}）")
                    continue

                eml_path = _save_eml(settings, fetched, links, client)
                outcomes = [_process_link(settings, state, store, fetched, l, eml_path, report, force)
                            for l in links]
                report.completed += outcomes.count("completed")
                report.expired += outcomes.count("expired")
                report.failed += outcomes.count("failed")
                if "failed" in outcomes:
                    state.record_message(env.message_id, "failed")
                else:
                    state.record_message(env.message_id, "completed", eml=str(eml_path))
                    if settings.mark_as_read:
                        client.mark_as_read(env.uid)
    except Exception as e:  # noqa: BLE001
        logger.exception("信件同步失敗")
        report.error = f"{type(e).__name__}: {e}"
    return report


def run_gmail_sync(settings: Settings, dry_run: bool = False, force: bool = False) -> SyncReport:
    return run_mail_sync(settings, dry_run=dry_run, force=force)
