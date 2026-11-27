from __future__ import annotations

import csv
import io
import math
from dataclasses import dataclass, field
from itertools import zip_longest
from pathlib import Path
from typing import Optional

ENCODINGS = ("utf-8-sig", "utf-8", "cp950", "big5")
REQUIRED_COLUMNS = ("id", "Address", "Response_Address", "Response_X", "Response_Y")


@dataclass
class AddressCandidate:
    address: str
    x: float
    y: float


@dataclass
class ParsedAddressRow:
    id: str
    address: str
    response_address: str
    response_x: str
    response_y: str
    status: str  # matched / multiple / not_found
    match_count: int
    candidates: list[AddressCandidate] = field(default_factory=list)
    primary_address: str = ""
    primary_x: Optional[float] = None
    primary_y: Optional[float] = None


@dataclass
class ParseSummary:
    total_count: int
    matched_count: int
    multiple_count: int
    not_found_count: int
    success_rate: float
    encoding: str
    source_file: str
    not_found_ids: list[str]
    multiple_ids: list[str]


@dataclass
class ParseResult:
    rows: list[ParsedAddressRow]
    summary: ParseSummary


def _safe_float(s: str) -> Optional[float]:
    try:
        v = float(s)
    except (TypeError, ValueError):
        return None
    if math.isnan(v) or math.isinf(v):
        return None
    return v


def _split(s: str) -> list[str]:
    return [p.strip() for p in (s or "").split(";") if p.strip()]


def _read_text(path: Path) -> tuple[str, str]:
    raw = path.read_bytes()
    last: Optional[Exception] = None
    for enc in ENCODINGS:
        try:
            return raw.decode(enc), enc
        except UnicodeDecodeError as e:
            last = e
    raise ValueError(f"無法解析 CSV 編碼：{last}")


def parse_row(rid: str, address: str, resp_addr: str, resp_x: str, resp_y: str) -> ParsedAddressRow:
    addrs, xs, ys = _split(resp_addr), _split(resp_x), _split(resp_y)
    candidates: list[AddressCandidate] = []
    for a, x, y in zip_longest(addrs, xs, ys, fillvalue=""):
        fx, fy = _safe_float(x), _safe_float(y)
        if fx is None or fy is None:
            continue
        candidates.append(AddressCandidate(address=a, x=fx, y=fy))

    if not candidates:
        return ParsedAddressRow(rid, address, resp_addr, resp_x, resp_y, "not_found", 0)

    first = candidates[0]
    return ParsedAddressRow(
        id=rid, address=address, response_address=resp_addr, response_x=resp_x, response_y=resp_y,
        status="matched" if len(candidates) == 1 else "multiple",
        match_count=len(candidates), candidates=candidates,
        primary_address=first.address, primary_x=first.x, primary_y=first.y,
    )


def parse_tgos_csv(csv_path: str | Path) -> ParseResult:
    path = Path(csv_path)
    text, enc = _read_text(path)
    reader = csv.DictReader(io.StringIO(text, newline=""))
    fieldnames = [(c or "").strip() for c in (reader.fieldnames or [])]
    missing = [c for c in REQUIRED_COLUMNS if c not in fieldnames]
    if missing:
        raise ValueError(f"CSV 缺少必要欄位：{', '.join(missing)}（目前欄位：{', '.join(fieldnames)}）")
    reader.fieldnames = fieldnames

    rows: list[ParsedAddressRow] = []
    for rec in reader:
        if not any((v or "").strip() for v in rec.values() if isinstance(v, str)):
            continue
        rows.append(parse_row(
            (rec.get("id") or "").strip(),
            (rec.get("Address") or "").strip(),
            (rec.get("Response_Address") or "").strip(),
            (rec.get("Response_X") or "").strip(),
            (rec.get("Response_Y") or "").strip(),
        ))

    matched = sum(1 for r in rows if r.status == "matched")
    multiple = sum(1 for r in rows if r.status == "multiple")
    not_found = sum(1 for r in rows if r.status == "not_found")
    total = len(rows)
    summary = ParseSummary(
        total_count=total, matched_count=matched, multiple_count=multiple, not_found_count=not_found,
        success_rate=round((matched + multiple) / total * 100, 2) if total else 0.0,
        encoding=enc, source_file=path.name,
        not_found_ids=[r.id for r in rows if r.status == "not_found"],
        multiple_ids=[r.id for r in rows if r.status == "multiple"],
    )
    return ParseResult(rows=rows, summary=summary)
