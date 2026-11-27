from __future__ import annotations

import gc
import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from .tgos_parser import ParseResult

try:  # pragma: no cover - 環境相依
    import pyodbc
except ImportError:  # pragma: no cover
    pyodbc = None  # type: ignore[assignment]

ACCESS_DRIVER = "Microsoft Access Driver (*.mdb, *.accdb)"

BATCH_FIELDS = [
    "gmail_uid", "message_id", "sender", "subject", "email_date", "download_url", "job_id",
    "expires_at", "eml_path", "downloaded_csv_path", "parsed_csv_path", "parsed_json_path",
    "summary_json_path", "status", "error_message",
]

TABLES_DDL: dict[str, tuple[str, list[str]]] = {
    "email_runs": (
        """CREATE TABLE email_runs (
            id COUNTER PRIMARY KEY,
            batch_key TEXT(255) NOT NULL,
            gmail_uid TEXT(64),
            message_id TEXT(255),
            sender LONGTEXT,
            subject LONGTEXT,
            email_date TEXT(64),
            download_url LONGTEXT,
            job_id TEXT(128),
            expires_at TEXT(32),
            eml_path LONGTEXT,
            downloaded_csv_path LONGTEXT,
            parsed_csv_path LONGTEXT,
            parsed_json_path LONGTEXT,
            summary_json_path LONGTEXT,
            status TEXT(32) NOT NULL,
            error_message LONGTEXT,
            total_count LONG,
            matched_count LONG,
            multiple_count LONG,
            not_found_count LONG,
            processed_at TEXT(64) NOT NULL
        )""",
        ["CREATE UNIQUE INDEX idx_email_runs_batch_key ON email_runs (batch_key)"],
    ),
    "address_results": (
        """CREATE TABLE address_results (
            id COUNTER PRIMARY KEY,
            batch_id LONG NOT NULL REFERENCES email_runs(id),
            row_id TEXT(64) NOT NULL,
            input_address LONGTEXT NOT NULL,
            response_address LONGTEXT,
            response_x LONGTEXT,
            response_y LONGTEXT,
            status TEXT(32) NOT NULL,
            match_count LONG NOT NULL,
            primary_address LONGTEXT,
            primary_x DOUBLE,
            primary_y DOUBLE,
            candidates_json LONGTEXT NOT NULL
        )""",
        [
            "CREATE UNIQUE INDEX idx_results_batch_row ON address_results (batch_id, row_id)",
            "CREATE INDEX idx_results_batch ON address_results (batch_id)",
        ],
    ),
    "address_candidates": (
        """CREATE TABLE address_candidates (
            id COUNTER PRIMARY KEY,
            result_id LONG NOT NULL REFERENCES address_results(id),
            candidate_index LONG NOT NULL,
            address LONGTEXT NOT NULL,
            x DOUBLE,
            y DOUBLE
        )""",
        ["CREATE INDEX idx_candidates_result ON address_candidates (result_id)"],
    ),
}


def _create_empty_accdb(db_path: Path) -> None:
    try:
        import pythoncom
        import win32com.client
    except ImportError as e:
        raise RuntimeError("建立 Access 資料庫需要 pywin32，請執行：pip install pywin32") from e

    pythoncom.CoInitialize()
    try:
        errors: list[str] = []
        try:
            catalog = win32com.client.Dispatch("ADOX.Catalog")
            catalog.Create(f"Provider=Microsoft.ACE.OLEDB.12.0;Data Source={db_path};")
            try:
                catalog.ActiveConnection.Close()
            except Exception:  # noqa: BLE001
                pass
            del catalog
            gc.collect()
        except Exception as e:  # noqa: BLE001
            errors.append(f"ADOX: {e}")
        if not db_path.exists():
            try:
                dbe = win32com.client.Dispatch("DAO.DBEngine.120")
                db = dbe.CreateDatabase(str(db_path), ";LANGID=0x0409;CP=1252;COUNTRY=0")
                db.Close()
                del db, dbe
                gc.collect()
            except Exception as e:  # noqa: BLE001
                errors.append(f"DAO: {e}")
        if not db_path.exists():
            raise RuntimeError("無法建立 Access 資料庫檔案：" + " | ".join(errors))
    finally:
        pythoncom.CoUninitialize()


class AccessStore:
    def __init__(self, db_path: Path):
        if pyodbc is None:
            raise RuntimeError("寫入 Access 需要 pyodbc，請執行：pip install pyodbc")
        if ACCESS_DRIVER not in pyodbc.drivers():
            raise RuntimeError(f"找不到 ODBC 驅動「{ACCESS_DRIVER}」，請安裝與 Python 位元數相同的 Access Database Engine。")
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.db_path.exists():
            _create_empty_accdb(self.db_path)
        self._init_schema()

    def _connect(self):
        conn_str = f"DRIVER={{{ACCESS_DRIVER}}};DBQ={self.db_path};"
        try:
            return pyodbc.connect(conn_str, autocommit=False)
        except pyodbc.Error as e:
            msg = str(e)
            if any(k in msg for k in ("Could not lock", "exclusively", "-1028", "already in use")):
                raise RuntimeError(
                    f"Access 資料庫被鎖定或以獨佔模式開啟，請關閉 Microsoft Access 後重試：{self.db_path}"
                ) from e
            raise

    def _init_schema(self) -> None:
        conn = self._connect()
        try:
            cur = conn.cursor()
            existing = {row.table_name.lower() for row in cur.tables(tableType="TABLE")}
            for name, (ddl, indexes) in TABLES_DDL.items():
                if name in existing:
                    continue
                cur.execute(ddl)
                conn.commit()
                for idx in indexes:
                    cur.execute(idx)
                    conn.commit()
        finally:
            conn.close()

    @staticmethod
    def _identity(cur) -> int:
        return int(cur.execute("SELECT @@IDENTITY").fetchone()[0])

    def save_batch(self, batch_meta: dict[str, Any], parse_result: Optional[ParseResult]) -> int:
        batch_key = batch_meta["batch_key"]
        values = {k: batch_meta.get(k) for k in BATCH_FIELDS}
        values["status"] = values["status"] or "completed"
        if parse_result:
            s = parse_result.summary
            counts = [s.total_count, s.matched_count, s.multiple_count, s.not_found_count]
        else:
            counts = [None, None, None, None]
        processed_at = batch_meta.get("processed_at") or datetime.now().isoformat(timespec="seconds")

        conn = self._connect()
        try:
            cur = conn.cursor()
            row = cur.execute("SELECT id FROM email_runs WHERE batch_key = ?", batch_key).fetchone()
            cols = BATCH_FIELDS + ["total_count", "matched_count", "multiple_count",
                                   "not_found_count", "processed_at"]
            params = [values[k] for k in BATCH_FIELDS] + counts + [processed_at]
            if row is None:
                cur.execute(
                    f"INSERT INTO email_runs (batch_key, {', '.join(cols)}) "
                    f"VALUES (?, {', '.join('?' for _ in cols)})",
                    [batch_key, *params],
                )
                batch_id = self._identity(cur)
            else:
                batch_id = int(row[0])
                cur.execute(
                    f"UPDATE email_runs SET {', '.join(f'{c} = ?' for c in cols)} WHERE id = ?",
                    [*params, batch_id],
                )

            if parse_result:
                cur.execute(
                    "DELETE FROM address_candidates WHERE result_id IN "
                    "(SELECT id FROM address_results WHERE batch_id = ?)", batch_id)
                cur.execute("DELETE FROM address_results WHERE batch_id = ?", batch_id)
                for r in parse_result.rows:
                    cur.execute(
                        """INSERT INTO address_results (batch_id, row_id, input_address,
                           response_address, response_x, response_y, status, match_count,
                           primary_address, primary_x, primary_y, candidates_json)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        batch_id, r.id, r.address, r.response_address, r.response_x, r.response_y,
                        r.status, r.match_count, r.primary_address, r.primary_x, r.primary_y,
                        json.dumps([asdict(c) for c in r.candidates], ensure_ascii=False),
                    )
                    result_id = self._identity(cur)
                    for i, c in enumerate(r.candidates):
                        cur.execute(
                            "INSERT INTO address_candidates (result_id, candidate_index, address, x, y) "
                            "VALUES (?, ?, ?, ?, ?)",
                            result_id, i, c.address, c.x, c.y,
                        )
            conn.commit()
            return batch_id
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    @staticmethod
    def _row_dict(cur, row) -> dict[str, Any]:
        return {d[0]: v for d, v in zip(cur.description, row)}

    def get_batch_by_key(self, batch_key: str) -> Optional[dict[str, Any]]:
        conn = self._connect()
        try:
            cur = conn.cursor()
            row = cur.execute("SELECT * FROM email_runs WHERE batch_key = ?", batch_key).fetchone()
            return self._row_dict(cur, row) if row else None
        finally:
            conn.close()

    def list_recent_runs(self, limit: int = 20) -> list[dict[str, Any]]:
        conn = self._connect()
        try:
            cur = conn.cursor()
            rows = cur.execute(
                f"SELECT TOP {int(limit)} * FROM email_runs ORDER BY processed_at DESC, id DESC"
            ).fetchall()
            return [self._row_dict(cur, r) for r in rows]
        finally:
            conn.close()

    def get_batch_results(self, batch_id: int, status: Optional[str] = None,
                          keyword: str = "") -> list[dict[str, Any]]:
        conn = self._connect()
        try:
            cur = conn.cursor()
            sql = "SELECT * FROM address_results WHERE batch_id = ?"
            params: list[Any] = [batch_id]
            if status and status != "all":
                sql += " AND status = ?"
                params.append(status)
            rows = [self._row_dict(cur, r) for r in cur.execute(sql + " ORDER BY id ASC", params).fetchall()]
        finally:
            conn.close()
        from .sqlite_store import filter_result_rows
        return filter_result_rows(rows, keyword)
