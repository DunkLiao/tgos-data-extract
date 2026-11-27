from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from .tgos_parser import AddressCandidate, ParsedAddressRow, ParseResult, ParseSummary

SCHEMA = """
CREATE TABLE IF NOT EXISTS email_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_key TEXT UNIQUE NOT NULL,
    gmail_uid TEXT,
    message_id TEXT,
    sender TEXT,
    subject TEXT,
    email_date TEXT,
    download_url TEXT,
    job_id TEXT,
    expires_at TEXT,
    eml_path TEXT,
    downloaded_csv_path TEXT,
    parsed_csv_path TEXT,
    parsed_json_path TEXT,
    summary_json_path TEXT,
    status TEXT NOT NULL,
    error_message TEXT,
    total_count INTEGER,
    matched_count INTEGER,
    multiple_count INTEGER,
    not_found_count INTEGER,
    processed_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS address_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_id INTEGER NOT NULL REFERENCES email_runs(id) ON DELETE CASCADE,
    row_id TEXT NOT NULL,
    input_address TEXT NOT NULL,
    response_address TEXT,
    response_x TEXT,
    response_y TEXT,
    status TEXT NOT NULL,
    match_count INTEGER NOT NULL,
    primary_address TEXT,
    primary_x REAL,
    primary_y REAL,
    candidates_json TEXT NOT NULL,
    UNIQUE(batch_id, row_id)
);
CREATE TABLE IF NOT EXISTS address_candidates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    result_id INTEGER NOT NULL REFERENCES address_results(id) ON DELETE CASCADE,
    candidate_index INTEGER NOT NULL,
    address TEXT NOT NULL,
    x REAL,
    y REAL
);
CREATE INDEX IF NOT EXISTS idx_results_batch ON address_results(batch_id);
CREATE INDEX IF NOT EXISTS idx_candidates_result ON address_candidates(result_id);
"""

BATCH_FIELDS = [
    "gmail_uid", "message_id", "sender", "subject", "email_date", "download_url", "job_id",
    "expires_at", "eml_path", "downloaded_csv_path", "parsed_csv_path", "parsed_json_path",
    "summary_json_path", "status", "error_message",
]


class SqliteStore:
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        return conn

    def save_batch(self, batch_meta: dict[str, Any], parse_result: Optional[ParseResult]) -> int:
        batch_key = batch_meta["batch_key"]
        values = {k: batch_meta.get(k) for k in BATCH_FIELDS}
        values["status"] = values["status"] or "completed"
        if parse_result:
            s = parse_result.summary
            counts = (s.total_count, s.matched_count, s.multiple_count, s.not_found_count)
        else:
            counts = (None, None, None, None)
        now = batch_meta.get("processed_at") or datetime.now().isoformat(timespec="seconds")

        conn = self._connect()
        try:
            with conn:
                conn.execute(
                    f"""INSERT INTO email_runs (batch_key, {', '.join(BATCH_FIELDS)},
                        total_count, matched_count, multiple_count, not_found_count, processed_at)
                        VALUES (?, {', '.join('?' for _ in BATCH_FIELDS)}, ?, ?, ?, ?, ?)
                        ON CONFLICT(batch_key) DO UPDATE SET
                        {', '.join(f'{k}=excluded.{k}' for k in BATCH_FIELDS)},
                        total_count=excluded.total_count, matched_count=excluded.matched_count,
                        multiple_count=excluded.multiple_count, not_found_count=excluded.not_found_count,
                        processed_at=excluded.processed_at""",
                    [batch_key, *[values[k] for k in BATCH_FIELDS], *counts, now],
                )
                batch_id = conn.execute(
                    "SELECT id FROM email_runs WHERE batch_key = ?", (batch_key,)
                ).fetchone()["id"]

                if parse_result:
                    conn.execute("DELETE FROM address_results WHERE batch_id = ?", (batch_id,))
                    for r in parse_result.rows:
                        cur = conn.execute(
                            """INSERT INTO address_results (batch_id, row_id, input_address,
                               response_address, response_x, response_y, status, match_count,
                               primary_address, primary_x, primary_y, candidates_json)
                               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                            (batch_id, r.id, r.address, r.response_address, r.response_x,
                             r.response_y, r.status, r.match_count, r.primary_address,
                             r.primary_x, r.primary_y,
                             json.dumps([asdict(c) for c in r.candidates], ensure_ascii=False)),
                        )
                        result_id = cur.lastrowid
                        for i, c in enumerate(r.candidates):
                            conn.execute(
                                """INSERT INTO address_candidates (result_id, candidate_index, address, x, y)
                                   VALUES (?, ?, ?, ?, ?)""",
                                (result_id, i, c.address, c.x, c.y),
                            )
            return batch_id
        finally:
            conn.close()

    def export_all_batches(self) -> list[tuple[dict[str, Any], Optional[ParseResult]]]:
        """讀出所有批次，重建成可直接餵給其他 Store.save_batch 的 (batch_meta, parse_result)。"""
        out: list[tuple[dict[str, Any], Optional[ParseResult]]] = []
        conn = self._connect()
        try:
            for run in conn.execute("SELECT * FROM email_runs ORDER BY id ASC").fetchall():
                meta: dict[str, Any] = {"batch_key": run["batch_key"], "processed_at": run["processed_at"]}
                for k in BATCH_FIELDS:
                    meta[k] = run[k]

                res_rows = conn.execute(
                    "SELECT * FROM address_results WHERE batch_id = ? ORDER BY id ASC", (run["id"],)
                ).fetchall()
                if not res_rows:
                    out.append((meta, None))
                    continue

                rows: list[ParsedAddressRow] = []
                for r in res_rows:
                    cands = [
                        AddressCandidate(address=c["address"], x=c["x"], y=c["y"])
                        for c in conn.execute(
                            "SELECT * FROM address_candidates WHERE result_id = ? ORDER BY candidate_index ASC",
                            (r["id"],),
                        ).fetchall()
                    ]
                    rows.append(ParsedAddressRow(
                        id=r["row_id"], address=r["input_address"],
                        response_address=r["response_address"] or "",
                        response_x=r["response_x"] or "", response_y=r["response_y"] or "",
                        status=r["status"], match_count=r["match_count"], candidates=cands,
                        primary_address=r["primary_address"] or "",
                        primary_x=r["primary_x"], primary_y=r["primary_y"],
                    ))
                total = len(rows)
                matched = sum(1 for x in rows if x.status == "matched")
                multiple = sum(1 for x in rows if x.status == "multiple")
                not_found = sum(1 for x in rows if x.status == "not_found")
                summary = ParseSummary(
                    total_count=total, matched_count=matched, multiple_count=multiple,
                    not_found_count=not_found,
                    success_rate=round((matched + multiple) / total * 100, 2) if total else 0.0,
                    encoding="sqlite", source_file=str(run["batch_key"]),
                    not_found_ids=[x.id for x in rows if x.status == "not_found"],
                    multiple_ids=[x.id for x in rows if x.status == "multiple"],
                )
                out.append((meta, ParseResult(rows=rows, summary=summary)))
            return out
        finally:
            conn.close()

    def get_batch_by_key(self, batch_key: str) -> Optional[dict[str, Any]]:
        conn = self._connect()
        try:
            row = conn.execute("SELECT * FROM email_runs WHERE batch_key = ?", (batch_key,)).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def list_recent_runs(self, limit: int = 20) -> list[dict[str, Any]]:
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT * FROM email_runs ORDER BY processed_at DESC, id DESC LIMIT ?", (limit,)
            ).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def get_batch_results(self, batch_id: int, status: Optional[str] = None,
                          keyword: str = "") -> list[dict[str, Any]]:
        conn = self._connect()
        try:
            sql = "SELECT * FROM address_results WHERE batch_id = ?"
            params: list[Any] = [batch_id]
            if status and status != "all":
                sql += " AND status = ?"
                params.append(status)
            rows = [dict(r) for r in conn.execute(sql + " ORDER BY id ASC", params).fetchall()]
        finally:
            conn.close()
        return filter_result_rows(rows, keyword)


def parse_candidates_json(raw: Any) -> list[dict[str, Any]]:
    try:
        data = json.loads(raw) if raw else []
    except (TypeError, ValueError):
        return []
    return data if isinstance(data, list) else []


def filter_result_rows(rows: list[dict[str, Any]], keyword: str) -> list[dict[str, Any]]:
    kw = (keyword or "").strip().lower()
    for r in rows:
        r["candidates"] = parse_candidates_json(r.get("candidates_json"))
    if not kw:
        return rows
    fields = ("row_id", "input_address", "response_address", "primary_address")
    return [r for r in rows if any(kw in str(r.get(f) or "").lower() for f in fields)]
