from __future__ import annotations

import csv
import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Optional

from .tgos_parser import ParsedAddressRow, ParseResult

CSV_COLUMNS = [
    "id", "Address", "Response_Address", "Response_X", "Response_Y",
    "status", "match_count", "primary_address", "primary_x", "primary_y",
]


@dataclass
class ExportPaths:
    csv_path: Path
    json_path: Path
    summary_path: Path


def row_to_dict(r: ParsedAddressRow) -> dict[str, Any]:
    return {
        "id": r.id,
        "address": r.address,
        "response_address": r.response_address,
        "response_x": r.response_x,
        "response_y": r.response_y,
        "status": r.status,
        "match_count": r.match_count,
        "primary_address": r.primary_address,
        "primary_x": r.primary_x,
        "primary_y": r.primary_y,
        "candidates": [asdict(c) for c in r.candidates],
    }


def _atomic_write(path: Path, data: str, encoding: str, newline: Optional[str] = None) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding=encoding, newline=newline) as f:
        f.write(data)
    os.replace(tmp, path)


def export_parse_result(
    parse_result: ParseResult,
    output_dir: Path,
    base_name: str,
    extra_metadata: Optional[dict[str, Any]] = None,
) -> ExportPaths:
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    metadata = dict(extra_metadata or {})
    summary = asdict(parse_result.summary)

    # CSV
    csv_path = output_dir / f"{base_name}_parsed.csv"
    tmp = csv_path.with_suffix(".csv.tmp")
    with tmp.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(CSV_COLUMNS)
        for r in parse_result.rows:
            w.writerow([
                r.id, r.address, r.response_address, r.response_x, r.response_y,
                r.status, r.match_count, r.primary_address,
                "" if r.primary_x is None else r.primary_x,
                "" if r.primary_y is None else r.primary_y,
            ])
    os.replace(tmp, csv_path)

    records = [row_to_dict(r) for r in parse_result.rows]

    json_path = output_dir / f"{base_name}_parsed.json"
    _atomic_write(
        json_path,
        json.dumps({"metadata": metadata, "summary": summary, "records": records},
                   ensure_ascii=False, indent=2),
        "utf-8",
    )

    summary_path = output_dir / f"{base_name}_summary.json"
    _atomic_write(
        summary_path,
        json.dumps({
            "metadata": metadata,
            "summary": summary,
            "not_found_records": [x for x in records if x["status"] == "not_found"],
            "multiple_records": [x for x in records if x["status"] == "multiple"],
        }, ensure_ascii=False, indent=2),
        "utf-8",
    )
    return ExportPaths(csv_path, json_path, summary_path)
