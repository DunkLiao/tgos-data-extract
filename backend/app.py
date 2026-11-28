from __future__ import annotations

import ctypes
import dataclasses
import logging
import os
import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, scrolledtext, ttk
from typing import Any, Callable, Optional

from dotenv import dotenv_values

from src.access_store import AccessStore
from src.config import (
    BACKEND_DIR,
    DEFAULT_ENV_PATH,
    ENV_EXAMPLE_PATH,
    ICON_PATH,
    Settings,
    load_settings,
    save_env_values,
    validate_mail_settings,
)
from src.outlook_client import list_outlook_accounts
from src.pipeline import SyncReport, run_local_parse, run_mail_sync, run_sync_sqlite_to_access
from src.sqlite_store import SqliteStore

logger = logging.getLogger("tgos.gui")

FONT = "Microsoft JhengHei UI"
LOG_FORMAT = "%(asctime)s [%(levelname)s] %(message)s"

# (key, label, kind)  kind: text / int / bool / password / choice
ENV_LEFT = [
    ("MAIL_SOURCE", "收信來源", "choice"),
    ("OUTLOOK_ACCOUNT", "Outlook 信箱帳號(選填)", "text"),
    ("OUTLOOK_FOLDER", "Outlook 資料夾", "text"),
    ("GMAIL_IMAP_HOST", "IMAP 主機", "text"),
    ("GMAIL_IMAP_PORT", "IMAP 連接埠", "int"),
    ("GMAIL_EMAIL", "Gmail 帳號", "text"),
    ("GMAIL_APP_PASSWORD", "應用程式密碼", "password"),
    ("GMAIL_MAILBOX", "信箱資料夾", "text"),
    ("GMAIL_SEARCH_FROM", "寄件者", "text"),
    ("GMAIL_SUBJECT_KEYWORD", "主旨關鍵字", "text"),
    ("GMAIL_LOOKBACK_DAYS", "回溯天數", "int"),
    ("GMAIL_ONLY_UNSEEN", "僅搜尋未讀信件", "bool"),
    ("GMAIL_MARK_AS_READ", "處理後標記已讀", "bool"),
]
ENV_RIGHT = [
    ("DATA_DIR", "資料輸出目錄", "text"),
    ("SQLITE_ENABLED", "寫入 SQLite", "bool"),
    ("SQLITE_DB_PATH", "SQLite 路徑", "text"),
    ("ACCESS_ENABLED", "寫入 Access", "bool"),
    ("ACCESS_DB_PATH", "Access 路徑", "text"),
    ("HTTP_TIMEOUT_SECONDS", "下載逾時(秒)", "int"),
    ("HTTP_MAX_RETRIES", "下載重試次數", "int"),
    ("WATCH_INTERVAL_SECONDS", "輪詢間隔(秒)", "int"),
    ("LOG_LEVEL", "Log 等級", "text"),
]


class QueueLogHandler(logging.Handler):
    def __init__(self, q: "queue.Queue[str]"):
        super().__init__()
        self.q = q
        self.setFormatter(logging.Formatter(LOG_FORMAT, datefmt="%H:%M:%S"))

    def emit(self, record: logging.LogRecord) -> None:
        try:
            self.q.put_nowait(self.format(record))
        except Exception:  # noqa: BLE001
            pass


def _open_path(path: Path) -> None:
    try:
        os.startfile(str(path))  # type: ignore[attr-defined]
    except Exception as e:  # noqa: BLE001
        messagebox.showerror("無法開啟", f"{path}\n{e}")


def _fmt(v: Any) -> str:
    return "" if v is None else str(v)


def _apply_icon(win: tk.Misc) -> None:
    if ICON_PATH.exists():
        try:
            win.iconbitmap(str(ICON_PATH))  # type: ignore[attr-defined]
        except tk.TclError:
            pass


class TgosBackendApp:
    def __init__(self, root: tk.Tk, env_path: Optional[Path] = None, settings: Optional[Settings] = None):
        self.root = root
        self.env_path = Path(env_path) if env_path else DEFAULT_ENV_PATH
        self.settings = settings or load_settings(self.env_path)
        self.busy = False
        self.watching = False
        self.watch_stop = threading.Event()
        self.log_queue: "queue.Queue[str]" = queue.Queue()
        self.log_handler = QueueLogHandler(self.log_queue)
        root_logger = logging.getLogger()
        root_logger.addHandler(self.log_handler)
        if root_logger.level == logging.NOTSET or root_logger.level > logging.INFO:
            root_logger.setLevel(logging.INFO)

        self.run_buttons: list[ttk.Button] = []
        self.batch_rows: dict[str, dict[str, Any]] = {}

        root.title("TGOS 回覆信件自動擷取與解析工具")
        root.geometry("1040x780")
        root.minsize(880, 660)
        _apply_icon(root)
        root.protocol("WM_DELETE_WINDOW", self._on_close)

        self._init_vars()
        self._build_ui()
        self._refresh_header()
        self._drain_log()

    # ------------------------------------------------------------------ vars
    def _init_vars(self) -> None:
        s = self.settings
        self.source_var = tk.StringVar(value=s.mail_source)
        self.force_var = tk.BooleanVar(value=False)
        self.unseen_var = tk.BooleanVar(value=s.only_unseen)
        self.mark_var = tk.BooleanVar(value=s.mark_as_read)
        self.sqlite_var = tk.BooleanVar(value=s.sqlite_enabled)
        self.access_var = tk.BooleanVar(value=s.access_enabled)
        self.lookback_var = tk.StringVar(value=str(s.lookback_days))
        self.interval_var = tk.StringVar(value=str(s.watch_interval))
        self.csv_var = tk.StringVar(value="")
        sample = BACKEND_DIR / "Address_Finish.csv"
        if sample.exists():
            self.csv_var.set(str(sample))
        self.db_kind_var = tk.StringVar(value="sqlite")
        self.status_filter_var = tk.StringVar(value="全部")
        self.keyword_var = tk.StringVar(value="")
        self.status_msg_var = tk.StringVar(value="就緒")
        self.header_gmail_var = tk.StringVar()
        self.header_db_var = tk.StringVar()
        self.summary_vars = {k: tk.StringVar(value="-") for k in
                             ("找到信件", "略過", "連結數", "成功", "過期", "失敗")}
        self.parse_summary_var = tk.StringVar(value="尚未解析")
        self.sync_summary_var = tk.StringVar(value="尚未同步")
        self.db_count_var = tk.StringVar(value="")
        self.env_vars: dict[str, tk.Variable] = {}

    # -------------------------------------------------------------------- UI
    def _build_ui(self) -> None:
        outer = ttk.Frame(self.root, padding=10)
        outer.pack(fill=tk.BOTH, expand=True)

        header = ttk.Frame(outer)
        header.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(header, text="TGOS 回覆信件自動擷取與解析", font=(FONT, 14, "bold")).pack(side=tk.LEFT)
        self.header_db_lbl = ttk.Label(header, textvariable=self.header_db_var, font=(FONT, 9))
        self.header_db_lbl.pack(side=tk.RIGHT, padx=(12, 0))
        self.header_gmail_lbl = ttk.Label(header, textvariable=self.header_gmail_var, font=(FONT, 9, "bold"))
        self.header_gmail_lbl.pack(side=tk.RIGHT)

        paned = ttk.PanedWindow(outer, orient=tk.VERTICAL)
        paned.pack(fill=tk.BOTH, expand=True)

        self.notebook = ttk.Notebook(paned)
        paned.add(self.notebook, weight=4)
        self.tab_gmail = ttk.Frame(self.notebook, padding=10)
        self.tab_local = ttk.Frame(self.notebook, padding=10)
        self.tab_db = ttk.Frame(self.notebook, padding=10)
        self.tab_env = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(self.tab_gmail, text=" 信件同步與輪詢 ")
        self.notebook.add(self.tab_local, text=" 本機 CSV 解析與資料庫同步 ")
        self.notebook.add(self.tab_db, text=" 資料庫檢視 ")
        self.notebook.add(self.tab_env, text=" 環境設定 (.env) ")
        self._build_gmail_tab()
        self._build_local_tab()
        self._build_db_tab()
        self._build_env_tab()

        log_frame = ttk.LabelFrame(paned, text=" 執行日誌 ", padding=6)
        paned.add(log_frame, weight=2)
        self.log_box = scrolledtext.ScrolledText(log_frame, height=8, state=tk.DISABLED,
                                                 font=("Consolas", 9), wrap=tk.WORD)
        self.log_box.pack(fill=tk.BOTH, expand=True)
        btns = ttk.Frame(log_frame)
        btns.pack(fill=tk.X, pady=(4, 0))
        ttk.Button(btns, text="清除日誌", command=self._clear_log).pack(side=tk.LEFT)
        ttk.Button(btns, text="開啟 Log 檔", command=self._open_log_file).pack(side=tk.LEFT, padx=6)

        status = ttk.Frame(outer)
        status.pack(fill=tk.X, pady=(6, 0))
        ttk.Label(status, textvariable=self.status_msg_var, font=(FONT, 9)).pack(side=tk.LEFT)
        self.progress = ttk.Progressbar(status, mode="indeterminate", length=160)
        self.progress.pack(side=tk.RIGHT)

    def _add_run_button(self, parent, text, command, **pack) -> ttk.Button:
        b = ttk.Button(parent, text=text, command=command)
        b.pack(**pack)
        self.run_buttons.append(b)
        return b

    # --- tab 1
    def _build_gmail_tab(self) -> None:
        f = self.tab_gmail
        opt = ttk.LabelFrame(f, text=" 本次執行選項（不會寫入 .env，要永久保存請至「環境設定」） ", padding=10)
        opt.pack(fill=tk.X)
        src_row = ttk.Frame(opt)
        src_row.pack(fill=tk.X, pady=(0, 6))
        ttk.Label(src_row, text="收信來源：").pack(side=tk.LEFT)
        ttk.Radiobutton(src_row, text="Gmail (IMAP)", value="gmail", variable=self.source_var,
                        command=self._refresh_header).pack(side=tk.LEFT, padx=(4, 14))
        ttk.Radiobutton(src_row, text="本機 Outlook (Classic)", value="outlook", variable=self.source_var,
                        command=self._refresh_header).pack(side=tk.LEFT)
        row1 = ttk.Frame(opt)
        row1.pack(fill=tk.X)
        for text, var in (("強制重跑已處理項目 (--force)", self.force_var),
                          ("僅搜尋未讀信件", self.unseen_var),
                          ("處理後標記已讀", self.mark_var),
                          ("寫入 SQLite", self.sqlite_var),
                          ("寫入 Access (.accdb)", self.access_var)):
            ttk.Checkbutton(row1, text=text, variable=var).pack(side=tk.LEFT, padx=(0, 14))
        row2 = ttk.Frame(opt)
        row2.pack(fill=tk.X, pady=(8, 0))
        ttk.Label(row2, text="回溯天數").pack(side=tk.LEFT)
        ttk.Spinbox(row2, from_=0, to=365, width=6, textvariable=self.lookback_var).pack(side=tk.LEFT, padx=(4, 18))
        ttk.Label(row2, text="輪詢間隔(秒)").pack(side=tk.LEFT)
        ttk.Spinbox(row2, from_=10, to=86400, width=8, textvariable=self.interval_var).pack(side=tk.LEFT, padx=4)

        act = ttk.Frame(f)
        act.pack(fill=tk.X, pady=10)
        self._add_run_button(act, "預覽搜尋 (--dry-run)", self._do_dry_run, side=tk.LEFT, ipady=4, ipadx=6)
        self._add_run_button(act, "執行一次同步 (--once)", self._do_once, side=tk.LEFT, padx=8, ipady=4, ipadx=6)
        self.watch_btn = self._add_run_button(act, "開始定時輪詢 (--watch)", self._start_watch,
                                              side=tk.LEFT, ipady=4, ipadx=6)
        self.stop_btn = ttk.Button(act, text="停止輪詢", command=self._stop_watch, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=8, ipady=4)
        ttk.Button(act, text="開啟 data 資料夾", command=lambda: self._open_dir(self.settings.data_dir)
                   ).pack(side=tk.RIGHT, ipady=4)
        ttk.Button(act, text="重新讀取 .env", command=self._reload_settings).pack(side=tk.RIGHT, padx=8, ipady=4)

        summ = ttk.LabelFrame(f, text=" 最近一次同步結果 ", padding=10)
        summ.pack(fill=tk.X)
        for i, (k, v) in enumerate(self.summary_vars.items()):
            cell = ttk.Frame(summ)
            cell.grid(row=0, column=i, padx=14)
            ttk.Label(cell, text=k, font=(FONT, 9)).pack()
            ttk.Label(cell, textvariable=v, font=(FONT, 16, "bold")).pack()

        ttk.Label(f, justify=tk.LEFT, font=(FONT, 9), foreground="#555555",
                  text="流程：從 Gmail (IMAP) 或本機 Classic Outlook 搜尋 TGOS 通知信 → 擷取內文下載連結 → 下載成果 CSV → 解析 → "
                       "輸出 CSV / JSON / 摘要 → 寫入 SQLite 與 Access。\n"
                       "已處理過的信件會自動略過，連結超過一週失效時標記為過期。").pack(anchor=tk.W, pady=(10, 0))

    # --- tab 2
    def _build_local_tab(self) -> None:
        f = self.tab_local
        a = ttk.LabelFrame(f, text=" A. 本機成果檔解析 (--parse-file) ", padding=10)
        a.pack(fill=tk.X)
        row = ttk.Frame(a)
        row.pack(fill=tk.X)
        ttk.Entry(row, textvariable=self.csv_var).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        ttk.Button(row, text="選擇 CSV 檔案...", command=self._choose_csv).pack(side=tk.RIGHT)
        row2 = ttk.Frame(a)
        row2.pack(fill=tk.X, pady=(8, 0))
        self._add_run_button(row2, "開始解析並匯出", self._do_parse_file, side=tk.LEFT, ipady=4, ipadx=6)
        ttk.Label(row2, text="（依「Gmail 同步」分頁的 SQLite / Access / 強制重跑選項寫入）",
                  font=(FONT, 9), foreground="#555555").pack(side=tk.LEFT, padx=10)
        ttk.Button(row2, text="開啟 parsed 資料夾", command=lambda: self._open_dir(self.settings.parsed_dir)
                   ).pack(side=tk.RIGHT)
        ttk.Label(a, textvariable=self.parse_summary_var, justify=tk.LEFT, font=(FONT, 9)).pack(anchor=tk.W, pady=(8, 0))

        b = ttk.LabelFrame(f, text=" B. SQLite 同步至 Access (--sync-to-access) ", padding=10)
        b.pack(fill=tk.X, pady=(12, 0))
        self.paths_lbl = ttk.Label(b, justify=tk.LEFT, font=(FONT, 9))
        self.paths_lbl.pack(anchor=tk.W)
        row3 = ttk.Frame(b)
        row3.pack(fill=tk.X, pady=(8, 0))
        self._add_run_button(row3, "將 SQLite 現有批次同步匯入 Access", self._do_sync_access,
                             side=tk.LEFT, ipady=4, ipadx=6)
        ttk.Button(row3, text="開啟資料庫資料夾", command=lambda: self._open_dir(self.settings.sqlite_path.parent)
                   ).pack(side=tk.RIGHT)
        ttk.Button(row3, text="開啟 Access (.accdb)", command=self._open_access).pack(side=tk.RIGHT, padx=8)
        ttk.Label(b, textvariable=self.sync_summary_var, justify=tk.LEFT, font=(FONT, 9)).pack(anchor=tk.W, pady=(8, 0))
        ttk.Label(b, font=(FONT, 9), foreground="#555555",
                  text="可重複執行，不會產生重複資料。同步時請勿以獨佔模式開啟 .accdb。").pack(anchor=tk.W)
        self._refresh_paths_label()

    # --- tab 3
    def _make_tree(self, parent, columns: list[tuple[str, str, int]], height: int = 6) -> ttk.Treeview:
        frame = ttk.Frame(parent)
        frame.pack(fill=tk.BOTH, expand=True)
        tree = ttk.Treeview(frame, columns=[c[0] for c in columns], show="headings", height=height)
        for key, title, width in columns:
            tree.heading(key, text=title)
            tree.column(key, width=width, anchor=tk.W, stretch=False)
        vs = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=tree.yview)
        hs = ttk.Scrollbar(frame, orient=tk.HORIZONTAL, command=tree.xview)
        tree.configure(yscrollcommand=vs.set, xscrollcommand=hs.set)
        tree.grid(row=0, column=0, sticky="nsew")
        vs.grid(row=0, column=1, sticky="ns")
        hs.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        return tree

    def _build_db_tab(self) -> None:
        f = self.tab_db
        bar = ttk.Frame(f)
        bar.pack(fill=tk.X)
        ttk.Radiobutton(bar, text="SQLite", value="sqlite", variable=self.db_kind_var,
                        command=self._refresh_db_viewer).pack(side=tk.LEFT)
        ttk.Radiobutton(bar, text="Access", value="access", variable=self.db_kind_var,
                        command=self._refresh_db_viewer).pack(side=tk.LEFT, padx=8)
        ttk.Button(bar, text="重新整理", command=self._refresh_db_viewer).pack(side=tk.LEFT, padx=8)
        ttk.Label(bar, textvariable=self.db_count_var, font=(FONT, 9)).pack(side=tk.LEFT, padx=8)

        runs_box = ttk.LabelFrame(f, text=" 批次 (email_runs) ", padding=4)
        runs_box.pack(fill=tk.BOTH, expand=True, pady=(6, 0))
        self.runs_tree = self._make_tree(runs_box, [
            ("id", "id", 40), ("status", "狀態", 80), ("gmail_uid", "uid", 60), ("total_count", "總筆數", 60),
            ("matched_count", "成功", 50), ("multiple_count", "多筆", 50), ("not_found_count", "找不到", 60),
            ("expires_at", "到期日", 90), ("processed_at", "處理時間", 140), ("job_id", "job_id", 300)], height=5)
        self.runs_tree.bind("<<TreeviewSelect>>", lambda _e: self._load_results())

        flt = ttk.Frame(f)
        flt.pack(fill=tk.X, pady=6)
        ttk.Label(flt, text="狀態").pack(side=tk.LEFT)
        ttk.Combobox(flt, textvariable=self.status_filter_var, width=12, state="readonly",
                     values=["全部", "matched", "multiple", "not_found"]).pack(side=tk.LEFT, padx=(4, 12))
        ttk.Label(flt, text="關鍵字").pack(side=tk.LEFT)
        e = ttk.Entry(flt, textvariable=self.keyword_var, width=28)
        e.pack(side=tk.LEFT, padx=4)
        e.bind("<Return>", lambda _e: self._load_results())
        ttk.Button(flt, text="篩選", command=self._load_results).pack(side=tk.LEFT, padx=4)
        ttk.Button(flt, text="清除", command=self._clear_filter).pack(side=tk.LEFT)
        ttk.Label(flt, text="（雙擊明細列可查看所有候選座標）", font=(FONT, 9), foreground="#555555"
                  ).pack(side=tk.LEFT, padx=10)

        res_box = ttk.LabelFrame(f, text=" 地址明細 (address_results) ", padding=4)
        res_box.pack(fill=tk.BOTH, expand=True)
        self.results_tree = self._make_tree(res_box, [
            ("row_id", "id", 50), ("status", "狀態", 80), ("match_count", "候選數", 60),
            ("input_address", "輸入地址", 260), ("primary_address", "比對結果(主)", 300),
            ("primary_x", "X", 100), ("primary_y", "Y", 100)], height=7)
        self.results_tree.bind("<Double-1>", self._show_detail)
        self.result_rows: dict[str, dict[str, Any]] = {}

    # --- tab 4
    def _build_env_tab(self) -> None:
        f = self.tab_env
        cols = ttk.Frame(f)
        cols.pack(fill=tk.BOTH, expand=True)
        for ci, (title, fields) in enumerate((("收信來源與搜尋條件", ENV_LEFT), ("輸出與系統", ENV_RIGHT))):
            box = ttk.LabelFrame(cols, text=f" {title} ", padding=10)
            box.grid(row=0, column=ci, sticky="nsew", padx=(0 if ci == 0 else 8, 0))
            cols.columnconfigure(ci, weight=1)
            for r, (key, label, kind) in enumerate(fields):
                ttk.Label(box, text=label).grid(row=r, column=0, sticky=tk.W, pady=3)
                if kind == "bool":
                    var: tk.Variable = tk.BooleanVar()
                    ttk.Checkbutton(box, variable=var).grid(row=r, column=1, sticky=tk.W, padx=8)
                elif kind == "choice":
                    var = tk.StringVar()
                    ttk.Combobox(box, textvariable=var, values=("gmail", "outlook"),
                                 state="readonly", width=31).grid(row=r, column=1, sticky="ew", padx=8)
                else:
                    var = tk.StringVar()
                    ent = ttk.Entry(box, textvariable=var, width=34, show="*" if kind == "password" else "")
                    ent.grid(row=r, column=1, sticky="ew", padx=8)
                    if kind == "password":
                        self.pwd_entry = ent
                self.env_vars[key] = var
            box.columnconfigure(1, weight=1)

        self.show_pwd_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(cols, text="顯示密碼", variable=self.show_pwd_var, command=self._toggle_pwd
                        ).grid(row=1, column=0, sticky=tk.W, pady=(4, 0))

        btns = ttk.Frame(f)
        btns.pack(fill=tk.X, pady=(10, 0))
        ttk.Button(btns, text="儲存至 .env", command=self._save_env).pack(side=tk.LEFT, ipady=4, ipadx=6)
        ttk.Button(btns, text="從 .env 重新載入", command=self._reload_settings).pack(side=tk.LEFT, padx=8, ipady=4)
        ttk.Button(btns, text="以記事本開啟 .env", command=self._open_env_in_editor).pack(side=tk.LEFT, ipady=4)
        self._add_run_button(btns, "偵測本機 Outlook 信箱", self._detect_outlook_accounts,
                             side=tk.LEFT, padx=8, ipady=4)
        self._load_env_form()

    # ------------------------------------------------------------- env / cfg
    def _load_env_form(self) -> None:
        example = ENV_EXAMPLE_PATH if ENV_EXAMPLE_PATH.exists() else (BACKEND_DIR / ".env.example")
        raw: dict[str, Any] = {}
        if example.exists():
            raw.update({k: v for k, v in dotenv_values(example).items() if v is not None})
        if self.env_path.exists():
            raw.update({k: v for k, v in dotenv_values(self.env_path).items() if v is not None})
        if raw.get("GMAIL_EMAIL", "") == "your_account@gmail.com":
            raw["GMAIL_EMAIL"] = ""
        if str(raw.get("GMAIL_APP_PASSWORD", "")).lower().startswith("xxxx"):
            raw["GMAIL_APP_PASSWORD"] = ""
        for key, var in self.env_vars.items():
            val = str(raw.get(key, ""))
            if isinstance(var, tk.BooleanVar):
                var.set(val.strip().lower() in {"1", "true", "yes", "y", "on"})
            else:
                var.set(val)

    def _toggle_pwd(self) -> None:
        self.pwd_entry.configure(show="" if self.show_pwd_var.get() else "*")

    def _save_env(self) -> None:
        updates: dict[str, str] = {}
        for key, label, kind in ENV_LEFT + ENV_RIGHT:
            var = self.env_vars[key]
            if kind == "bool":
                updates[key] = "true" if var.get() else "false"
            else:
                value = str(var.get()).strip()
                if kind == "int" and value:
                    try:
                        int(value)
                    except ValueError:
                        messagebox.showerror("格式錯誤", f"「{label}」必須是整數。")
                        return
                updates[key] = value
        try:
            save_env_values(self.env_path, updates)
        except OSError as e:
            messagebox.showerror("儲存失敗", str(e))
            return
        logger.info("已儲存設定至 %s", self.env_path)
        self._reload_settings(reload_form=False)
        messagebox.showinfo("已儲存", f"設定已寫入：\n{self.env_path}")

    def _reload_settings(self, reload_form: bool = True) -> None:
        self.settings = load_settings(self.env_path)
        s = self.settings
        self.source_var.set(s.mail_source)
        self.unseen_var.set(s.only_unseen)
        self.mark_var.set(s.mark_as_read)
        self.sqlite_var.set(s.sqlite_enabled)
        self.access_var.set(s.access_enabled)
        self.lookback_var.set(str(s.lookback_days))
        self.interval_var.set(str(s.watch_interval))
        if reload_form:
            self._load_env_form()
        self._refresh_header()
        self._refresh_paths_label()
        logger.info("已重新讀取設定：%s", self.env_path)

    def _open_env_in_editor(self) -> None:
        if not self.env_path.exists():
            save_env_values(self.env_path, {})
        try:
            os.startfile(str(self.env_path))  # type: ignore[attr-defined]
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("無法開啟", str(e))

    def _effective_settings(self) -> Settings:
        def to_int(var: tk.StringVar, default: int, lo: int, hi: int) -> int:
            try:
                return max(lo, min(hi, int(var.get())))
            except ValueError:
                return default

        s = self.settings
        return dataclasses.replace(
            s,
            mail_source=self.source_var.get() or s.mail_source,
            lookback_days=to_int(self.lookback_var, s.lookback_days, 0, 365),
            watch_interval=to_int(self.interval_var, s.watch_interval, 10, 86400),
            only_unseen=self.unseen_var.get(),
            mark_as_read=self.mark_var.get(),
            sqlite_enabled=self.sqlite_var.get(),
            access_enabled=self.access_var.get(),
        )

    def _refresh_header(self) -> None:
        eff = self._effective_settings()
        err = validate_mail_settings(eff)
        if eff.mail_source == "outlook":
            if err:
                self.header_gmail_var.set("Outlook：不可用")
                self.header_gmail_lbl.configure(foreground="#b91c1c")
            else:
                acct = eff.outlook_account or "預設帳號"
                folder = eff.outlook_folder or "INBOX"
                self.header_gmail_var.set(f"Outlook：{acct} / {folder}")
                self.header_gmail_lbl.configure(foreground="#15803d")
        else:
            if err:
                self.header_gmail_var.set("Gmail：未設定")
                self.header_gmail_lbl.configure(foreground="#b91c1c")
            else:
                self.header_gmail_var.set(f"Gmail：{eff.gmail_email}")
                self.header_gmail_lbl.configure(foreground="#15803d")
        self.header_db_var.set(
            f"SQLite：{'啟用' if self.settings.sqlite_enabled else '停用'}｜"
            f"Access：{'啟用' if self.settings.access_enabled else '停用'}")

    def _detect_outlook_accounts(self) -> None:
        def done(accounts: list[str]) -> None:
            if not accounts:
                messagebox.showinfo("偵測結果", "未偵測到 Classic Outlook 信箱帳號（請確認 Outlook 已設定帳號）。")
                return
            logger.info("偵測到 Outlook 信箱：%s", ", ".join(accounts))
            acct_var = self.env_vars.get("OUTLOOK_ACCOUNT")
            if acct_var is not None and not str(acct_var.get()).strip():
                acct_var.set(accounts[0])
            messagebox.showinfo("偵測結果", "偵測到以下 Outlook 信箱：\n" + "\n".join(accounts))

        self._run_task("偵測本機 Outlook 信箱", list_outlook_accounts, done)

    def _refresh_paths_label(self) -> None:
        def info(p: Path) -> str:
            return f"{p}  （{p.stat().st_size / 1024:,.0f} KB）" if p.exists() else f"{p}  （尚未建立）"

        self.paths_lbl.configure(
            text=f"SQLite：{info(self.settings.sqlite_path)}\nAccess：{info(self.settings.access_path)}")

    # ------------------------------------------------------------ task runner
    def _update_buttons(self) -> None:
        lock = self.busy or self.watching
        for b in self.run_buttons:
            b.configure(state=tk.DISABLED if lock else tk.NORMAL)
        self.stop_btn.configure(state=tk.NORMAL if self.watching else tk.DISABLED)
        if self.busy or self.watching:
            self.progress.start(12)
        else:
            self.progress.stop()

    def _set_status(self, msg: str) -> None:
        self.status_msg_var.set(msg)

    def _run_task(self, label: str, func: Callable[[], Any],
                  on_success: Optional[Callable[[Any], None]] = None) -> None:
        if self.busy or self.watching:
            return
        self.busy = True
        self._set_status(f"執行中：{label}…")
        self._update_buttons()
        logger.info("=" * 40)
        logger.info("開始：%s", label)

        def worker() -> None:
            try:
                result = func()
            except Exception as e:  # noqa: BLE001
                logger.exception("%s 失敗", label)
                msg = f"{type(e).__name__}: {e}"
                self.root.after(0, lambda: self._task_failed(label, msg))
                return
            self.root.after(0, lambda: self._task_done(label, result, on_success))

        threading.Thread(target=worker, daemon=True).start()

    def _task_done(self, label: str, result: Any, on_success: Optional[Callable[[Any], None]]) -> None:
        self.busy = False
        self._set_status(f"完成：{label}")
        self._update_buttons()
        if on_success:
            on_success(result)

    def _task_failed(self, label: str, msg: str) -> None:
        self.busy = False
        self._set_status(f"失敗：{label}")
        self._update_buttons()
        messagebox.showerror(f"{label} 失敗", msg)

    # ----------------------------------------------------------------- Gmail
    def _show_report(self, report: SyncReport) -> None:
        if report.error:
            logger.error("同步失敗：%s", report.error)
            messagebox.showerror("同步失敗", report.error)
            return
        for k, v in (("找到信件", report.emails_found), ("略過", report.emails_skipped),
                     ("連結數", report.links_found), ("成功", report.completed),
                     ("過期", report.expired), ("失敗", report.failed)):
            self.summary_vars[k].set(str(v))
        logger.info("完成：信件 %d｜略過 %d｜連結 %d｜成功 %d｜過期 %d｜失敗 %d",
                    report.emails_found, report.emails_skipped, report.links_found,
                    report.completed, report.expired, report.failed)

    def _do_dry_run(self) -> None:
        s, force = self._effective_settings(), self.force_var.get()
        self._run_task("預覽搜尋", lambda: run_mail_sync(s, dry_run=True, force=force), self._show_report)

    def _do_once(self) -> None:
        s, force = self._effective_settings(), self.force_var.get()

        def done(report: SyncReport) -> None:
            self._show_report(report)
            self._refresh_paths_label()
            self._refresh_db_viewer()

        self._run_task("執行一次同步", lambda: run_mail_sync(s, dry_run=False, force=force), done)

    def _start_watch(self) -> None:
        if self.busy or self.watching:
            return
        s, force = self._effective_settings(), self.force_var.get()
        err = validate_mail_settings(s)
        if err:
            messagebox.showerror("收信設定尚未完成", err)
            return
        self.watching = True
        self.watch_stop.clear()
        self._update_buttons()
        self._set_status(f"輪詢中（每 {s.watch_interval} 秒）")
        logger.info("開始定時輪詢，每 %d 秒（可按「停止輪詢」結束）", s.watch_interval)
        threading.Thread(target=self._watch_worker, args=(s, force), daemon=True).start()

    def _watch_worker(self, s: Settings, force: bool) -> None:
        while not self.watch_stop.is_set():
            self.root.after(0, lambda: self._set_status("輪詢中：同步執行中…"))
            try:
                report = run_mail_sync(s, dry_run=False, force=force)
                self.root.after(0, lambda r=report: self._on_watch_cycle(r))
            except Exception as e:  # noqa: BLE001
                logger.exception("輪詢同步失敗")
                msg = str(e)
                self.root.after(0, lambda: self._set_status(f"輪詢中：上次失敗（{msg}）"))
            for remaining in range(s.watch_interval, 0, -1):
                if self.watch_stop.wait(1):
                    break
                if remaining % 5 == 0 or remaining <= 3:
                    self.root.after(0, lambda r=remaining: self._set_status(f"輪詢中：{r} 秒後再次同步"))
        self.root.after(0, self._on_watch_stopped)

    def _on_watch_cycle(self, report: SyncReport) -> None:
        if report.error:
            logger.error("輪詢同步失敗：%s", report.error)
            return
        self._show_report(report)
        self._refresh_paths_label()
        self._refresh_db_viewer()

    def _on_watch_stopped(self) -> None:
        self.watching = False
        self._update_buttons()
        self._set_status("已停止輪詢")
        logger.info("已停止輪詢")

    def _stop_watch(self) -> None:
        self.watch_stop.set()
        self._set_status("正在停止輪詢…")

    # ------------------------------------------------------------- local tab
    def _choose_csv(self) -> None:
        path = filedialog.askopenfilename(
            title="選擇 TGOS 成果 CSV", initialdir=str(BACKEND_DIR),
            filetypes=[("CSV 檔案", "*.csv"), ("所有檔案", "*.*")])
        if path:
            self.csv_var.set(path)

    def _do_parse_file(self) -> None:
        path = self.csv_var.get().strip()
        if not path:
            messagebox.showwarning("尚未選擇檔案", "請先選擇 TGOS 成果 CSV。")
            return
        s, force = self._effective_settings(), self.force_var.get()

        def done(out) -> None:
            sm = out.parse_result.summary
            lines = [f"{sm.source_file}（編碼 {sm.encoding}）：總 {sm.total_count}｜成功 {sm.matched_count}｜"
                     f"多筆 {sm.multiple_count}｜找不到 {sm.not_found_count}｜成功率 {sm.success_rate}%",
                     f"CSV：{out.paths.csv_path}"]
            if s.sqlite_enabled:
                lines.append(f"SQLite batch_id={out.sqlite_batch_id}")
            if s.access_enabled:
                lines.append(f"Access batch_id={out.access_batch_id}")
            lines += [f"[警告] {e}" for e in out.db_errors]
            self.parse_summary_var.set("\n".join(lines))
            for ln in lines:
                logger.info(ln)
            self._refresh_paths_label()
            self._refresh_db_viewer()
            if out.db_errors:
                messagebox.showwarning("部分寫入失敗", "\n".join(out.db_errors))

        self._run_task("本機 CSV 解析", lambda: run_local_parse(s, Path(path), force=force), done)

    def _do_sync_access(self) -> None:
        s = self.settings

        def done(rep) -> None:
            if rep.error:
                self.sync_summary_var.set(f"同步失敗：{rep.error}")
                messagebox.showerror("同步失敗", rep.error)
                return
            msg = f"同步完成：批次 {rep.batches_synced}｜地址結果 {rep.results_synced}｜候選 {rep.candidates_synced}"
            self.sync_summary_var.set(msg)
            logger.info(msg)
            self._refresh_paths_label()
            self._refresh_db_viewer()

        self._run_task("SQLite → Access 同步", lambda: run_sync_sqlite_to_access(s), done)

    def _open_access(self) -> None:
        if self.settings.access_path.exists():
            _open_path(self.settings.access_path)
        else:
            messagebox.showinfo("尚未建立", "Access 資料庫尚未建立，請先執行同步或解析。")

    def _open_dir(self, path: Path) -> None:
        path.mkdir(parents=True, exist_ok=True)
        _open_path(path)

    # ------------------------------------------------------------- DB viewer
    def _open_store(self):
        if self.db_kind_var.get() == "sqlite":
            if not self.settings.sqlite_path.exists():
                return None
            return SqliteStore(self.settings.sqlite_path)
        if not self.settings.access_path.exists():
            return None
        return AccessStore(self.settings.access_path)

    def _refresh_db_viewer(self) -> None:
        self.runs_tree.delete(*self.runs_tree.get_children())
        self.results_tree.delete(*self.results_tree.get_children())
        self.batch_rows.clear()
        self.result_rows.clear()
        try:
            store = self._open_store()
            if store is None:
                self.db_count_var.set("資料庫尚未建立")
                return
            runs = store.list_recent_runs(200)
        except Exception as e:  # noqa: BLE001
            logger.exception("讀取資料庫失敗")
            self.db_count_var.set(f"讀取失敗：{e}")
            return
        cols = self.runs_tree["columns"]
        for r in runs:
            iid = self.runs_tree.insert("", tk.END, values=[_fmt(r.get(c)) for c in cols])
            self.batch_rows[iid] = r
        self.db_count_var.set(f"共 {len(runs)} 個批次")

    def _clear_filter(self) -> None:
        self.status_filter_var.set("全部")
        self.keyword_var.set("")
        self._load_results()

    def _load_results(self) -> None:
        self.results_tree.delete(*self.results_tree.get_children())
        self.result_rows.clear()
        sel = self.runs_tree.selection()
        if not sel:
            return
        batch = self.batch_rows.get(sel[0])
        if not batch:
            return
        status = self.status_filter_var.get()
        status = None if status == "全部" else status
        try:
            store = self._open_store()
            rows = store.get_batch_results(int(batch["id"]), status, self.keyword_var.get()) if store else []
        except Exception as e:  # noqa: BLE001
            logger.exception("讀取明細失敗")
            messagebox.showerror("讀取明細失敗", str(e))
            return
        cols = self.results_tree["columns"]
        for r in rows:
            iid = self.results_tree.insert("", tk.END, values=[_fmt(r.get(c)) for c in cols])
            self.result_rows[iid] = r
        self.db_count_var.set(f"批次 {batch['id']}：顯示 {len(rows)} 筆")

    def _show_detail(self, _event=None) -> None:
        sel = self.results_tree.selection()
        if not sel:
            return
        row = self.result_rows.get(sel[0])
        if not row:
            return
        win = tk.Toplevel(self.root)
        win.title(f"明細 — id {row.get('row_id')}")
        win.geometry("720x420")
        _apply_icon(win)
        win.transient(self.root)
        top = ttk.Frame(win, padding=10)
        top.pack(fill=tk.BOTH, expand=True)
        info = ttk.Frame(top)
        info.pack(fill=tk.X)
        fields = [("id", "row_id"), ("狀態", "status"), ("候選數", "match_count"), ("輸入地址", "input_address"),
                  ("回傳地址(原始)", "response_address"), ("回傳 X(原始)", "response_x"),
                  ("回傳 Y(原始)", "response_y"), ("主要地址", "primary_address"),
                  ("主要 X", "primary_x"), ("主要 Y", "primary_y")]
        for i, (label, key) in enumerate(fields):
            ttk.Label(info, text=label, font=(FONT, 9, "bold")).grid(row=i, column=0, sticky=tk.NW, pady=1)
            ttk.Label(info, text=_fmt(row.get(key)), wraplength=520, justify=tk.LEFT).grid(
                row=i, column=1, sticky=tk.W, padx=10, pady=1)
        ttk.Label(top, text="候選清單", font=(FONT, 9, "bold")).pack(anchor=tk.W, pady=(10, 2))
        tree = self._make_tree(top, [("i", "#", 40), ("address", "地址", 380), ("x", "X", 110), ("y", "Y", 110)],
                               height=4)
        for i, c in enumerate(row.get("candidates") or []):
            tree.insert("", tk.END, values=[i, c.get("address", ""), c.get("x", ""), c.get("y", "")])

    # ------------------------------------------------------------------- log
    def _drain_log(self) -> None:
        lines = []
        try:
            while True:
                lines.append(self.log_queue.get_nowait())
        except queue.Empty:
            pass
        if lines:
            self.log_box.configure(state=tk.NORMAL)
            self.log_box.insert(tk.END, "\n".join(lines) + "\n")
            self.log_box.see(tk.END)
            self.log_box.configure(state=tk.DISABLED)
        self._drain_id = self.root.after(100, self._drain_log)

    def _clear_log(self) -> None:
        self.log_box.configure(state=tk.NORMAL)
        self.log_box.delete("1.0", tk.END)
        self.log_box.configure(state=tk.DISABLED)

    def _open_log_file(self) -> None:
        p = self.settings.logs_dir / "backend.log"
        if p.exists():
            _open_path(p)
        else:
            messagebox.showinfo("尚無 Log 檔", f"尚未產生：{p}")

    # ----------------------------------------------------------------- close
    def _on_close(self) -> None:
        self.watch_stop.set()
        try:
            self.root.after_cancel(self._drain_id)
        except Exception:  # noqa: BLE001
            pass
        logging.getLogger().removeHandler(self.log_handler)
        self.root.destroy()


def main(env_path: Optional[Path] = None) -> None:
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("tgos.backend.gmail.extractor")
    except Exception:  # noqa: BLE001
        pass

    settings = load_settings(Path(env_path) if env_path else DEFAULT_ENV_PATH)
    settings.logs_dir.mkdir(parents=True, exist_ok=True)
    fh = logging.FileHandler(settings.logs_dir / "backend.log", encoding="utf-8")
    fh.setFormatter(logging.Formatter(LOG_FORMAT, datefmt="%H:%M:%S"))
    logging.getLogger().addHandler(fh)

    root = tk.Tk()
    try:
        ttk.Style().theme_use("vista")
    except tk.TclError:
        pass
    TgosBackendApp(root, env_path=Path(env_path) if env_path else None, settings=settings)
    root.mainloop()


if __name__ == "__main__":
    main()
