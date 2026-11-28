from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from dotenv import dotenv_values

BACKEND_DIR = (
    Path(sys.executable).resolve().parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parent.parent
)
RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", BACKEND_DIR))
DEFAULT_ENV_PATH = BACKEND_DIR / ".env"
ICON_PATH = RESOURCE_DIR / "assets" / "app_icon.ico"
ENV_EXAMPLE_PATH = RESOURCE_DIR / ".env.example"

PLACEHOLDER_EMAILS = {"", "your_account@gmail.com"}
VALID_MAIL_SOURCES = ("gmail", "outlook")


@dataclass
class Settings:
    mail_source: str = "gmail"
    outlook_account: str = ""
    outlook_folder: str = "INBOX"
    imap_host: str = "imap.gmail.com"
    imap_port: int = 993
    gmail_email: str = ""
    gmail_app_password: str = ""
    mailbox: str = "INBOX"
    search_from: str = "tgos99@gmail.com"
    subject_keyword: str = "全國門牌地址定位服務-批次地址定位服務結果通知信"
    lookback_days: int = 14
    only_unseen: bool = False
    mark_as_read: bool = False
    data_dir: Path = BACKEND_DIR / "data"
    sqlite_path: Path = BACKEND_DIR / "data" / "tgos_results.db"
    sqlite_enabled: bool = True
    access_enabled: bool = True
    access_path: Path = BACKEND_DIR / "data" / "tgos_results.accdb"
    http_timeout: int = 30
    http_max_retries: int = 3
    watch_interval: int = 300
    log_level: str = "INFO"

    @property
    def emails_dir(self) -> Path:
        return self.data_dir / "emails"

    @property
    def downloads_dir(self) -> Path:
        return self.data_dir / "downloads"

    @property
    def parsed_dir(self) -> Path:
        return self.data_dir / "parsed"

    @property
    def logs_dir(self) -> Path:
        return self.data_dir / "logs"

    @property
    def state_path(self) -> Path:
        return self.data_dir / "state.json"


def _to_bool(value: Optional[str], default: bool = False) -> bool:
    if value is None or value == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def _to_int(value: Optional[str], default: int) -> int:
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return default


def _resolve(path_str: str) -> Path:
    p = Path(path_str)
    return p if p.is_absolute() else (BACKEND_DIR / p).resolve()


def load_settings(env_path: Optional[Path] = None) -> Settings:
    env_path = Path(env_path) if env_path else DEFAULT_ENV_PATH
    values = dotenv_values(env_path) if env_path.exists() else {}

    def get(key: str, default: str = "") -> str:
        v = values.get(key)
        if v is None or v == "":
            v = os.getenv(key)
        return default if v is None or v == "" else str(v).strip()

    defaults = Settings()
    data_dir = _resolve(get("DATA_DIR", "data"))
    sqlite_default = str(data_dir / "tgos_results.db") if not get("SQLITE_DB_PATH") else get("SQLITE_DB_PATH")
    mail_source = get("MAIL_SOURCE", defaults.mail_source).lower()
    if mail_source not in VALID_MAIL_SOURCES:
        mail_source = defaults.mail_source

    return Settings(
        mail_source=mail_source,
        outlook_account=get("OUTLOOK_ACCOUNT", defaults.outlook_account),
        outlook_folder=get("OUTLOOK_FOLDER", defaults.outlook_folder),
        imap_host=get("GMAIL_IMAP_HOST", defaults.imap_host),
        imap_port=_to_int(get("GMAIL_IMAP_PORT"), defaults.imap_port),
        gmail_email=get("GMAIL_EMAIL"),
        gmail_app_password="".join(get("GMAIL_APP_PASSWORD").split()),
        mailbox=get("GMAIL_MAILBOX", defaults.mailbox),
        search_from=get("GMAIL_SEARCH_FROM", defaults.search_from),
        subject_keyword=get("GMAIL_SUBJECT_KEYWORD", defaults.subject_keyword),
        lookback_days=_to_int(get("GMAIL_LOOKBACK_DAYS"), defaults.lookback_days),
        only_unseen=_to_bool(get("GMAIL_ONLY_UNSEEN"), False),
        mark_as_read=_to_bool(get("GMAIL_MARK_AS_READ"), False),
        data_dir=data_dir,
        sqlite_path=_resolve(sqlite_default),
        sqlite_enabled=_to_bool(get("SQLITE_ENABLED"), True),
        access_enabled=_to_bool(get("ACCESS_ENABLED"), True),
        access_path=_resolve(get("ACCESS_DB_PATH") or str(data_dir / "tgos_results.accdb")),
        http_timeout=_to_int(get("HTTP_TIMEOUT_SECONDS"), defaults.http_timeout),
        http_max_retries=_to_int(get("HTTP_MAX_RETRIES"), defaults.http_max_retries),
        watch_interval=_to_int(get("WATCH_INTERVAL_SECONDS"), defaults.watch_interval),
        log_level=get("LOG_LEVEL", defaults.log_level).upper(),
    )


def validate_gmail_credentials(settings: Settings) -> Optional[str]:
    """回傳錯誤訊息；None 代表設定可用。"""
    email = settings.gmail_email.strip()
    pwd = settings.gmail_app_password
    if email in PLACEHOLDER_EMAILS:
        return "尚未設定 GMAIL_EMAIL，請複製 .env.example 為 .env 並填入您的 Gmail 帳號。"
    if not pwd or pwd.lower().startswith("xxxx"):
        return "尚未設定 GMAIL_APP_PASSWORD，請於 Google 帳號建立「應用程式密碼」並填入 .env。"
    return None


def validate_mail_settings(settings: Settings) -> Optional[str]:
    """依收信來源驗證設定；None 代表設定可用。"""
    if settings.mail_source == "outlook":
        if sys.platform != "win32":
            return "本機 Outlook 僅支援 Windows 作業系統。"
        try:
            import pythoncom  # noqa: F401
            import win32com.client  # noqa: F401
        except ImportError:
            return "使用本機 Outlook 需要 pywin32 套件，請執行：pip install pywin32"
        return None
    return validate_gmail_credentials(settings)


def save_env_values(env_path: Path, updates: dict[str, str]) -> None:
    """更新 .env 中指定的 KEY（保留註解與其他設定），不存在的 KEY 會附加在最後。"""
    env_path = Path(env_path)
    if env_path.exists():
        lines = env_path.read_text(encoding="utf-8-sig").splitlines()
    elif ENV_EXAMPLE_PATH.exists():
        lines = ENV_EXAMPLE_PATH.read_text(encoding="utf-8-sig").splitlines()
    elif (BACKEND_DIR / ".env.example").exists():
        lines = (BACKEND_DIR / ".env.example").read_text(encoding="utf-8-sig").splitlines()
    else:
        lines = []

    clean = {k: " ".join(str(v).split("\n")).replace("\r", "").strip() for k, v in updates.items()}
    remaining = dict(clean)
    out: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            key = stripped.split("=", 1)[0].strip()
            if key in remaining:
                out.append(f"{key}={remaining.pop(key)}")
                continue
        out.append(line)
    for key, value in remaining.items():
        out.append(f"{key}={value}")

    env_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = env_path.with_suffix(env_path.suffix + ".tmp")
    tmp.write_text("\n".join(out) + "\n", encoding="utf-8")
    os.replace(tmp, env_path)
