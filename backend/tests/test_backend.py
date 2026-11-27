from __future__ import annotations

import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock

import pytest
import requests

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from src.config import Settings, load_settings, validate_gmail_credentials  # noqa: E402
from src.exporter import export_parse_result  # noqa: E402
from src.file_downloader import build_save_path, download_csv, is_allowed_url  # noqa: E402
from src.gmail_client import GmailImapClient, imap_date, parse_envelope  # noqa: E402
from src.link_extractor import extract_from_eml_bytes, extract_tgos_links  # noqa: E402
from src.pipeline import run_gmail_sync, run_local_parse, run_sync_sqlite_to_access  # noqa: E402
from src.access_store import AccessStore  # noqa: E402
from src.sqlite_store import SqliteStore  # noqa: E402
from src.state_store import StateStore  # noqa: E402
from src.tgos_parser import parse_tgos_csv  # noqa: E402

SAMPLE_CSV = BACKEND_DIR / "Address_Finish.csv"
URL = ("https://www.tgos.tw/TGOS/VirtualDir/AddrBatchQuery/"
       "94825_03136284-1344-4141-ba56-57c2c372cff9/Address_Finish.csv")
BODY = f"""請注意：此郵件是系統自動傳送，請勿直接回覆此郵件。
請至下列連結取得比對成果檔：

{URL}

*** 注 意 ***
1.您下載比對成果檔的有效期限為一週，一週後(2026/12/5)系統將會自動刪除本次批次比對的成果檔
"""
VALID_CSV = "id,Address,Response_Address,Response_X,Response_Y\r\n1,A,B,121.1,25.1\r\n".encode("utf-8-sig")


def make_settings(tmp_path: Path) -> Settings:
    return Settings(
        data_dir=tmp_path / "data",
        sqlite_path=tmp_path / "data" / "t.db",
        access_path=tmp_path / "data" / "t.accdb",
    )


# ---------- link_extractor ----------
def test_extract_links_text_and_expiry():
    links = extract_tgos_links(BODY)
    assert len(links) == 1
    assert links[0].url == URL
    assert links[0].job_id == "94825_03136284-1344-4141-ba56-57c2c372cff9"
    assert links[0].filename == "Address_Finish.csv"
    assert links[0].expires_at == "2026-12-05"


def test_extract_links_html_dedup_and_filter():
    html_body = (f'<a href="{URL.replace("&", "&amp;")}">link</a> {URL} '
                 '<a href="https://evil.example.com/TGOS/VirtualDir/AddrBatchQuery/x/a.csv">bad</a>')
    links = extract_tgos_links("", html_body)
    assert [l.url for l in links] == [URL]


def test_extract_from_eml_rfc2047():
    raw = (
        "From: =?UTF-8?B?VEdPU+e2remBi+WcmOmaig==?= <tgos99@gmail.com>\r\n"
        "Subject: =?UTF-8?B?5YWo5ZyL6ZaA54mM5Zyw5Z2A5a6a5L2N5pyN5YuZ?=\r\n"
        "Message-ID: <abc@x>\r\nMIME-Version: 1.0\r\n"
        "Content-Type: text/plain; charset=utf-8\r\nContent-Transfer-Encoding: 8bit\r\n\r\n" + BODY
    ).encode("utf-8")
    text, _html, links = extract_from_eml_bytes(raw)
    assert URL in text and len(links) == 1


# ---------- file_downloader ----------
def _resp(status=200, content=VALID_CSV, ctype="text/csv"):
    r = MagicMock()
    r.status_code = status
    r.content = content
    r.headers = {"Content-Type": ctype}
    return r


def test_download_ok(tmp_path):
    sess = MagicMock()
    sess.get.return_value = _resp()
    res = download_csv(URL, tmp_path, "job1", "Address_Finish.csv", session=sess,
                       now=datetime(2026, 11, 27, 21, 0, 0))
    assert res.success and res.status == "downloaded"
    assert res.saved_path.name == "20261127_210000_job1_Address_Finish.csv"
    assert res.saved_path.read_bytes() == VALID_CSV


def test_download_404_expired(tmp_path):
    sess = MagicMock()
    sess.get.return_value = _resp(404, b"")
    res = download_csv(URL, tmp_path, "j", "a.csv", session=sess)
    assert res.status == "expired" and sess.get.call_count == 1


def test_download_html_rejected(tmp_path):
    sess = MagicMock()
    sess.get.return_value = _resp(200, b"<!DOCTYPE html><html></html>", "text/html")
    res = download_csv(URL, tmp_path, "j", "a.csv", session=sess)
    assert res.status == "invalid_content" and not list(tmp_path.glob("*.csv"))


def test_download_retry_5xx_then_ok(tmp_path):
    sess = MagicMock()
    sess.get.side_effect = [_resp(503, b""), requests.ConnectionError("x"), _resp()]
    res = download_csv(URL, tmp_path, "j", "a.csv", session=sess, max_retries=3, sleep=lambda s: None)
    assert res.success and sess.get.call_count == 3


def test_download_disallowed_host(tmp_path):
    bad = "https://evil.example.com/TGOS/VirtualDir/AddrBatchQuery/x/a.csv"
    assert not is_allowed_url(bad)
    res = download_csv(bad, tmp_path, "j", "a.csv", session=MagicMock())
    assert res.status == "failed"


def test_collision_safe_naming(tmp_path):
    now = datetime(2026, 1, 1, 0, 0, 0)
    p1 = build_save_path(tmp_path, "job", "a.csv", now)
    p1.write_text("x")
    p2 = build_save_path(tmp_path, "job", "a.csv", now)
    assert p1 != p2 and p2.name.endswith("_1.csv")


# ---------- tgos_parser ----------
def test_parse_sample():
    r = parse_tgos_csv(SAMPLE_CSV)
    s = r.summary
    assert (s.total_count, s.matched_count, s.multiple_count, s.not_found_count) == (100, 93, 5, 2)
    assert s.not_found_ids == ["18", "21"]
    assert s.multiple_ids == ["27", "52", "73", "79", "81"]
    assert s.success_rate == 98.0
    row27 = next(x for x in r.rows if x.id == "27")
    assert row27.status == "multiple" and row27.match_count == 2
    assert row27.candidates[1].x == 121.865739 and row27.candidates[1].y == 25.034044
    assert row27.primary_x == 121.865699
    row18 = next(x for x in r.rows if x.id == "18")
    assert row18.status == "not_found" and row18.primary_x is None


def test_parse_cp950(tmp_path):
    p = tmp_path / "cp.csv"
    p.write_bytes("id,Address,Response_Address,Response_X,Response_Y\r\n1,臺北市信義區,臺北市信義區福德街86號,121.5,25.0\r\n".encode("cp950"))
    r = parse_tgos_csv(p)
    assert r.summary.encoding == "cp950" and r.rows[0].status == "matched"


def test_parse_missing_columns(tmp_path):
    p = tmp_path / "bad.csv"
    p.write_text("a,b\n1,2\n", encoding="utf-8")
    with pytest.raises(ValueError):
        parse_tgos_csv(p)


# ---------- exporter + sqlite ----------
def test_export_and_sqlite(tmp_path):
    settings = make_settings(tmp_path)
    out = run_local_parse(settings, SAMPLE_CSV)
    raw = out.paths.csv_path.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf")
    header = raw.decode("utf-8-sig").splitlines()[0]
    assert header == "id,Address,Response_Address,Response_X,Response_Y,status,match_count,primary_address,primary_x,primary_y"
    data = json.loads(out.paths.json_path.read_text(encoding="utf-8"))
    assert len(data["records"]) == 100 and len(data["records"][26]["candidates"]) == 2
    summ = json.loads(out.paths.summary_path.read_text(encoding="utf-8"))
    assert len(summ["not_found_records"]) == 2 and len(summ["multiple_records"]) == 5

    def counts():
        c = sqlite3.connect(settings.sqlite_path)
        r = [c.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
             for t in ("email_runs", "address_results", "address_candidates")]
        c.close()
        return r

    assert counts() == [1, 100, 103]
    run_local_parse(settings, SAMPLE_CSV, force=True)  # idempotent
    assert counts() == [1, 100, 103]
    run = SqliteStore(settings.sqlite_path).get_batch_by_key(out.batch_key)
    assert (run["total_count"], run["matched_count"], run["multiple_count"], run["not_found_count"]) == (100, 93, 5, 2)


# ---------- gmail_client (mock) ----------
def test_imap_date_english():
    assert imap_date(datetime(2026, 11, 5)) == "05-Nov-2026"


def test_search_criteria_and_filter():
    settings = Settings(gmail_email="a@gmail.com", gmail_app_password="pw", lookback_days=14, only_unseen=True)
    client = GmailImapClient(settings)
    crit = client.build_search_criteria(datetime(2026, 11, 27))
    assert crit == ["FROM", '"tgos99@gmail.com"', "SINCE", '"13-Nov-2026"', "UNSEEN"]

    good_hdr = ("From: =?UTF-8?B?VEdPU+e2remBi+WcmOmaig==?= <tgos99@gmail.com>\r\n"
                f"Subject: {settings.subject_keyword}\r\nDate: Fri, 27 Nov 2026 10:00:00 +0800\r\n"
                "Message-ID: <m1@x>\r\n\r\n").encode()
    other_hdr = b"From: tgos99@gmail.com\r\nSubject: other\r\nMessage-ID: <m2@x>\r\n\r\n"
    conn = MagicMock()
    conn.select.return_value = ("OK", [b"1"])

    def uid(cmd, *args):
        if cmd == "SEARCH":
            return "OK", [b"1 2"]
        assert cmd == "FETCH" and "PEEK" in args[1]
        return "OK", [(b"x", good_hdr if args[0] == "1" else other_hdr), b")"]

    conn.uid.side_effect = uid
    client.conn = conn
    envs = client.search_envelopes(datetime(2026, 11, 27))
    assert [e.uid for e in envs] == ["1"]
    assert envs[0].message_id == "<m1@x>"
    search_args = conn.uid.call_args_list[0].args
    assert all(a is None or str(a).isascii() for a in search_args)


def test_parse_envelope_subject():
    env = parse_envelope("9", b"Subject: =?UTF-8?B?5YWo5ZyL?=\r\nFrom: x@y.z\r\n\r\n")
    assert env.subject == "全國"


# ---------- state_store / config / pipeline ----------
def test_state_store_dedup(tmp_path):
    p = tmp_path / "state.json"
    s = StateStore(p)
    assert not s.is_message_processed("m")
    s.record_message("m", "failed")
    assert not s.is_message_processed("m")
    s.record_message("m", "completed")
    s.record_job("j", "expired")
    s2 = StateStore(p)
    assert s2.is_message_processed("m") and s2.is_job_processed("j")


def test_config_and_credentials(tmp_path):
    env = tmp_path / ".env"
    env.write_text("GMAIL_EMAIL=me@gmail.com\nGMAIL_APP_PASSWORD=abcd efgh ijkl mnop\n", encoding="utf-8")
    s = load_settings(env)
    assert s.gmail_app_password == "abcdefghijklmnop"
    assert validate_gmail_credentials(s) is None
    assert validate_gmail_credentials(load_settings(tmp_path / "none.env")) is not None


def test_gmail_sync_without_credentials(tmp_path):
    report = run_gmail_sync(Settings(data_dir=tmp_path))
    assert report.error and "GMAIL_EMAIL" in report.error

# ---------- Access ----------
def access_counts(path: Path) -> list[int]:
    import pyodbc
    conn = pyodbc.connect(f"DRIVER={{Microsoft Access Driver (*.mdb, *.accdb)}};DBQ={path};")
    try:
        cur = conn.cursor()
        return [cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                for t in ("email_runs", "address_results", "address_candidates")]
    finally:
        conn.close()


def test_access_store_create_write_and_idempotent(tmp_path):
    import pyodbc
    settings = make_settings(tmp_path)
    out = run_local_parse(settings, SAMPLE_CSV)
    assert out.db_errors == [] and out.access_batch_id is not None
    assert settings.access_path.exists()
    assert access_counts(settings.access_path) == [1, 100, 103]

    conn = pyodbc.connect(f"DRIVER={{Microsoft Access Driver (*.mdb, *.accdb)}};DBQ={settings.access_path};")
    cur = conn.cursor()
    row = cur.execute("SELECT input_address, response_address, primary_x, candidates_json "
                      "FROM address_results WHERE row_id = '27'").fetchone()
    assert row[0] == "新北市雙溪區共和里東榮街25號"
    assert "東榮街24號" in row[1] and row[2] == 121.865699
    assert len(json.loads(row[3])) == 2
    nf = cur.execute("SELECT primary_x, primary_y, match_count FROM address_results WHERE row_id = '18'").fetchone()
    assert nf[0] is None and nf[1] is None and nf[2] == 0
    conn.close()

    run_local_parse(settings, SAMPLE_CSV, force=True)
    assert access_counts(settings.access_path) == [1, 100, 103]

    store = AccessStore(settings.access_path)
    run = store.get_batch_by_key(out.batch_key)
    assert (run["total_count"], run["matched_count"], run["multiple_count"], run["not_found_count"]) == (100, 93, 5, 2)
    assert len(store.list_recent_runs(5)) == 1


def test_sync_sqlite_to_access(tmp_path):
    settings = make_settings(tmp_path)
    settings.access_enabled = False
    run_local_parse(settings, SAMPLE_CSV)  # 只寫 SQLite
    SqliteStore(settings.sqlite_path).save_batch(
        {"batch_key": "gmail:<x>:job_expired", "status": "expired", "job_id": "job_expired",
         "error_message": "連結已失效", "processed_at": "2026-11-01T10:00:00"}, None)
    assert not settings.access_path.exists()

    settings.access_enabled = True
    for _ in range(2):  # 第二次驗證冪等
        rep = run_sync_sqlite_to_access(settings)
        assert rep.error is None
        assert (rep.batches_synced, rep.results_synced, rep.candidates_synced) == (2, 100, 103)
        assert access_counts(settings.access_path) == [2, 100, 103]
    expired = AccessStore(settings.access_path).get_batch_by_key("gmail:<x>:job_expired")
    assert expired["status"] == "expired" and expired["processed_at"] == "2026-11-01T10:00:00"


def test_sync_without_sqlite(tmp_path):
    rep = run_sync_sqlite_to_access(make_settings(tmp_path))
    assert rep.error and "SQLite" in rep.error

# ---------- GUI 相關 ----------
def test_save_env_values(tmp_path):
    from src.config import save_env_values
    env = tmp_path / ".env"
    env.write_text("# 註解保留\nGMAIL_EMAIL=old@gmail.com\nKEEP_ME=1\n", encoding="utf-8")
    save_env_values(env, {"GMAIL_EMAIL": "new@gmail.com", "GMAIL_LOOKBACK_DAYS": "30",
                          "GMAIL_APP_PASSWORD": "abcd\nefgh"})
    text = env.read_text(encoding="utf-8")
    assert "# 註解保留" in text and "KEEP_ME=1" in text
    assert "GMAIL_EMAIL=new@gmail.com" in text and "old@gmail.com" not in text
    s = load_settings(env)
    assert s.gmail_email == "new@gmail.com" and s.lookback_days == 30
    assert s.gmail_app_password == "abcd" + "efgh"


def test_get_batch_results_sqlite_and_access(tmp_path):
    settings = make_settings(tmp_path)
    out = run_local_parse(settings, SAMPLE_CSV)
    for store, bid in ((SqliteStore(settings.sqlite_path), out.sqlite_batch_id),
                       (AccessStore(settings.access_path), out.access_batch_id)):
        assert len(store.get_batch_results(bid)) == 100
        assert len(store.get_batch_results(bid, "multiple")) == 5
        assert len(store.get_batch_results(bid, "not_found")) == 2
        hit = store.get_batch_results(bid, None, "雙溪")
        assert len(hit) == 1 and hit[0]["row_id"] == "27" and len(hit[0]["candidates"]) == 2


def test_gui_smoke(tmp_path):
    import tkinter as tk
    from src.config import save_env_values
    import app as gui

    env = tmp_path / ".env"
    save_env_values(env, {"DATA_DIR": str(tmp_path / "data"),
                          "SQLITE_DB_PATH": str(tmp_path / "data" / "g.db"),
                          "ACCESS_DB_PATH": str(tmp_path / "data" / "g.accdb")})
    settings = load_settings(env)
    run_local_parse(settings, SAMPLE_CSV)
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("無可用的 Tk 顯示環境")
    root.withdraw()
    app = gui.TgosBackendApp(root, env_path=env, settings=settings)
    root.update_idletasks()
    assert len(app.notebook.tabs()) == 4
    for kind, expect_status in (("sqlite", 3), ("access", 3)):
        app.db_kind_var.set(kind)
        app._refresh_db_viewer()
        assert len(app.runs_tree.get_children()) == 1
        app.runs_tree.selection_set(app.runs_tree.get_children()[0])
        app._load_results()
        assert len(app.results_tree.get_children()) == 100
        app.status_filter_var.set("multiple")
        app._load_results()
        assert len(app.results_tree.get_children()) == 5
        app.status_filter_var.set("全部")
    app.env_vars["GMAIL_LOOKBACK_DAYS"].set("21")
    app._save_env.__func__  # 方法存在
    app._on_close()


def test_icon_assets_exist():
    from src.config import ICON_PATH
    assert (BACKEND_DIR / "assets" / "app_icon.png").is_file()
    assert (BACKEND_DIR / "assets" / "app_icon.ico").is_file()
    assert ICON_PATH.is_file()
