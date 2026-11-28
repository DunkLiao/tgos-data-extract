from __future__ import annotations

import gc
import hashlib
import logging
import re
from datetime import datetime, timedelta
from email.message import EmailMessage
from pathlib import Path
from typing import Any, Callable, Optional

from .config import Settings
from .gmail_client import EmailEnvelope, FetchedEmail

logger = logging.getLogger(__name__)

OL_FOLDER_INBOX = 6
OL_MAIL_ITEM = 43
OL_MSG = 3
PR_INTERNET_MESSAGE_ID = "http://schemas.microsoft.com/mapi/proptag/0x1035001F"
PR_SENDER_SMTP_ADDRESS = "http://schemas.microsoft.com/mapi/proptag/0x5D01001F"
INBOX_ALIASES = {"", "inbox", "收件匣"}


def _short_uid(entry_id: str) -> str:
    """產生固定長度（23 字元）的識別碼，以相容 Access email_runs.gmail_uid TEXT(64) 限制。"""
    digest = hashlib.sha1(entry_id.encode("utf-8", "replace")).hexdigest()[:20]
    return f"ol:{digest}"


def _to_naive_local(dt: Any) -> Optional[datetime]:
    """將 pywintypes.datetime 或 Python datetime 正規化為無時區的本機時間。"""
    if dt is None:
        return None
    if isinstance(dt, datetime):
        if dt.tzinfo is not None:
            try:
                return dt.astimezone().replace(tzinfo=None)
            except (OSError, OverflowError, ValueError):
                return dt.replace(tzinfo=None)
        return dt
    return None


def _get_mapi_prop(item: Any, proptag: str) -> str:
    try:
        accessor = getattr(item, "PropertyAccessor", None)
        if accessor is None:
            return ""
        val = accessor.GetProperty(proptag)
        return str(val).strip() if val else ""
    except Exception:  # noqa: BLE001
        return ""


def _extract_sender(item: Any) -> str:
    name = str(getattr(item, "SenderName", "") or "").strip()
    addr = str(getattr(item, "SenderEmailAddress", "") or "").strip()
    addr_type = str(getattr(item, "SenderEmailType", "") or "").strip().upper()

    if addr_type == "EX":
        smtp = _get_mapi_prop(item, PR_SENDER_SMTP_ADDRESS)
        if not smtp:
            try:
                sender_obj = getattr(item, "Sender", None)
                if sender_obj is not None:
                    ex_user = sender_obj.GetExchangeUser()
                    if ex_user is not None:
                        smtp = str(getattr(ex_user, "PrimarySmtpAddress", "") or "").strip()
            except Exception:  # noqa: BLE001
                pass
        if smtp:
            addr = smtp

    if name and addr and name.lower() != addr.lower():
        return f"{name} <{addr}>"
    return addr or name


def _extract_message_id(item: Any, entry_id: str) -> str:
    msg_id = _get_mapi_prop(item, PR_INTERNET_MESSAGE_ID)
    return msg_id or f"outlook:{entry_id}"


def _synthesize_eml_bytes(fetched: FetchedEmail) -> bytes:
    env = fetched.envelope
    msg = EmailMessage()
    if env.sender:
        msg["From"] = env.sender
    if env.subject:
        msg["Subject"] = env.subject
    if env.date_raw:
        msg["Date"] = env.date_raw
    if env.message_id:
        msg["Message-ID"] = env.message_id
    msg.set_content(fetched.text_body or "")
    if fetched.html_body:
        msg.add_alternative(fetched.html_body, subtype="html")
    return msg.as_bytes()


def _translate_com_error(exc: Exception) -> RuntimeError:
    msg = str(exc)
    hresult = getattr(exc, "hresult", None)
    args_codes = [a for a in getattr(exc, "args", ()) if isinstance(a, int)]
    codes = {hresult, *args_codes}
    if -2146959355 in codes or "-2146959355" in msg or "CO_E_SERVER_EXEC_FAILURE" in msg:
        return RuntimeError(
            "無法連線至本機 Outlook（權限層級不一致或 Outlook 尚未回應）。"
            "請確認本工具與 Outlook (classic) 皆以相同使用者權限執行（勿一邊以系統管理員身分執行）。"
        )
    if (
        -2147221005 in codes
        or -2147221164 in codes
        or "-2147221005" in msg
        or "-2147221164" in msg
        or "無效的類別字串" in msg
        or "Invalid class string" in msg
    ):
        return RuntimeError(
            "找不到傳統版桌面 Outlook（Outlook classic）的 COM 元件。"
            "請確認已安裝傳統版 Microsoft Outlook（新版 New Outlook for Windows 不支援本機 COM 自動化）。"
        )
    return RuntimeError(f"無法連線至本機 Outlook：{exc}")


def _find_subfolder(parent: Any, name: str) -> Any:
    target = name.strip().lower()
    for sub in getattr(parent, "Folders", []):
        if str(getattr(sub, "Name", "") or "").strip().lower() == target:
            return sub
    return None


def _walk_folder(root: Any, segments: list[str]) -> Optional[Any]:
    cur = root
    for seg in segments:
        nxt = _find_subfolder(cur, seg)
        if nxt is None:
            return None
        cur = nxt
    return cur


def _resolve_folder(namespace: Any, account: str, folder_path: str) -> Any:
    acct = (account or "").strip()
    inbox: Any = None
    root: Any = None

    if not acct:
        inbox = namespace.GetDefaultFolder(OL_FOLDER_INBOX)
        try:
            root = namespace.DefaultStore.GetRootFolder()
        except Exception:  # noqa: BLE001
            root = getattr(inbox, "Parent", None)
    else:
        acct_lower = acct.lower()
        matched_store: Any = None
        available: list[str] = []

        for acc in getattr(namespace, "Accounts", []):
            smtp = str(getattr(acc, "SmtpAddress", "") or "").strip()
            disp = str(getattr(acc, "DisplayName", "") or "").strip()
            for candidate in (smtp, disp):
                if candidate and candidate not in available:
                    available.append(candidate)
            if acct_lower in {smtp.lower(), disp.lower()}:
                matched_store = getattr(acc, "DeliveryStore", None)
                break

        if matched_store is None:
            for st in getattr(namespace, "Stores", []):
                disp = str(getattr(st, "DisplayName", "") or "").strip()
                if disp and disp not in available:
                    available.append(disp)
                if disp.lower() == acct_lower:
                    matched_store = st
                    break

        if matched_store is None:
            avail_text = "、".join(available) if available else "（無可用信箱）"
            raise RuntimeError(f"找不到 Outlook 信箱「{acct}」。目前偵測到的信箱：{avail_text}")

        inbox = matched_store.GetDefaultFolder(OL_FOLDER_INBOX)
        try:
            root = matched_store.GetRootFolder()
        except Exception:  # noqa: BLE001
            root = getattr(inbox, "Parent", None)

    segments = [s.strip() for s in re.split(r"[/\\]+", (folder_path or "").strip()) if s.strip()]
    if not segments or (len(segments) == 1 and segments[0].lower() in INBOX_ALIASES):
        return inbox

    if segments[0].lower() in INBOX_ALIASES:
        found = _walk_folder(inbox, segments[1:])
    else:
        found = _walk_folder(inbox, segments)
        if found is None and root is not None:
            found = _walk_folder(root, segments)

    if found is None:
        raise RuntimeError(f"找不到 Outlook 資料夾「{folder_path}」。")
    return found


def list_outlook_accounts(app_factory: Optional[Callable[[], Any]] = None) -> list[str]:
    """列出本機 Classic Outlook 已設定的信箱帳號或資料檔名稱。"""
    use_com = app_factory is None
    if use_com:
        import pythoncom
        import win32com.client

        pythoncom.CoInitialize()
    try:
        app = app_factory() if app_factory is not None else win32com.client.Dispatch("Outlook.Application")
        ns = app.GetNamespace("MAPI")
        results: list[str] = []
        for acc in getattr(ns, "Accounts", []):
            val = str(getattr(acc, "SmtpAddress", "") or getattr(acc, "DisplayName", "") or "").strip()
            if val and val not in results:
                results.append(val)
        for st in getattr(ns, "Stores", []):
            val = str(getattr(st, "DisplayName", "") or "").strip()
            if val and val not in results:
                results.append(val)
        return results
    except Exception as exc:  # noqa: BLE001
        raise _translate_com_error(exc) from exc
    finally:
        if use_com:
            import pythoncom

            pythoncom.CoUninitialize()


class OutlookMapiClient:
    """透過 Windows COM (MAPI) 讀取本機 Classic Outlook 信件。"""

    def __init__(self, settings: Settings, app_factory: Optional[Callable[[], Any]] = None):
        self.settings = settings
        self._app_factory = app_factory
        self._com_initialized = False
        self.app: Any = None
        self.namespace: Any = None
        self._entry_ids: dict[str, str] = {}

    def __enter__(self) -> "OutlookMapiClient":
        self.connect()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def connect(self) -> None:
        if self._app_factory is not None:
            self.app = self._app_factory()
            self.namespace = self.app.GetNamespace("MAPI")
            return

        import pythoncom
        import win32com.client

        pythoncom.CoInitialize()
        self._com_initialized = True
        try:
            self.app = win32com.client.Dispatch("Outlook.Application")
            self.namespace = self.app.GetNamespace("MAPI")
        except Exception as exc:  # noqa: BLE001
            self.close()
            raise _translate_com_error(exc) from exc

    def close(self) -> None:
        self.namespace = None
        self.app = None
        gc.collect()
        if self._com_initialized:
            import pythoncom

            try:
                pythoncom.CoUninitialize()
            except Exception:  # noqa: BLE001
                pass
            self._com_initialized = False

    def search_envelopes(self, now: Optional[datetime] = None) -> list[EmailEnvelope]:
        assert self.namespace is not None
        folder = _resolve_folder(self.namespace, self.settings.outlook_account, self.settings.outlook_folder)
        items = folder.Items
        if self.settings.only_unseen:
            items = items.Restrict("[UnRead] = True")
        try:
            items.Sort("[ReceivedTime]", True)
        except Exception:  # noqa: BLE001
            pass

        now_local = _to_naive_local(now) or datetime.now()
        cutoff = now_local - timedelta(days=max(self.settings.lookback_days, 0))
        keyword = self.settings.subject_keyword.strip()
        from_filter = self.settings.search_from.strip().lower()

        results: list[EmailEnvelope] = []
        for item in items:
            if getattr(item, "Class", None) != OL_MAIL_ITEM:
                continue

            recv_dt = _to_naive_local(getattr(item, "ReceivedTime", None))
            if recv_dt is not None and recv_dt < cutoff:
                break

            subject = " ".join(str(getattr(item, "Subject", "") or "").split())
            if keyword and keyword not in subject:
                continue

            sender = _extract_sender(item)
            if from_filter and from_filter not in sender.lower():
                continue

            entry_id = str(getattr(item, "EntryID", "") or "")
            if not entry_id:
                continue
            uid = _short_uid(entry_id)
            self._entry_ids[uid] = entry_id

            date_iso = recv_dt.isoformat(timespec="seconds") if recv_dt is not None else ""
            date_raw = date_iso
            results.append(
                EmailEnvelope(
                    uid=uid,
                    message_id=_extract_message_id(item, entry_id),
                    sender=sender,
                    subject=subject,
                    date_raw=date_raw,
                    date_iso=date_iso,
                )
            )

        results.reverse()
        return results

    def _get_item(self, uid: str) -> Any:
        assert self.namespace is not None
        entry_id = self._entry_ids.get(uid, uid)
        return self.namespace.GetItemFromID(entry_id)

    def fetch_email(self, envelope: EmailEnvelope) -> FetchedEmail:
        item = self._get_item(envelope.uid)
        text_body = str(getattr(item, "Body", "") or "")
        html_body = str(getattr(item, "HTMLBody", "") or "")
        return FetchedEmail(envelope=envelope, raw_bytes=b"", text_body=text_body, html_body=html_body)

    def save_raw(self, fetched: FetchedEmail, dest_dir: Path, base_name: str) -> Path:
        dest_dir.mkdir(parents=True, exist_ok=True)
        msg_path = (dest_dir / f"{base_name}.msg").resolve()
        try:
            item = self._get_item(fetched.envelope.uid)
            item.SaveAs(str(msg_path), OL_MSG)
            if msg_path.exists():
                return msg_path
        except Exception as exc:  # noqa: BLE001
            logger.warning("Outlook SaveAs(.msg) 失敗，改以 .eml 備份：%s", exc)

        eml_path = dest_dir / f"{base_name}.eml"
        eml_path.write_bytes(_synthesize_eml_bytes(fetched))
        return eml_path

    def mark_as_read(self, uid: str) -> None:
        item = self._get_item(uid)
        item.UnRead = False
        item.Save()
