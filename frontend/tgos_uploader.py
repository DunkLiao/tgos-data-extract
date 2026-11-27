from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass, field
from datetime import datetime
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from typing import Callable, Optional
import urllib.error
import urllib.request

from dotenv import dotenv_values
from playwright.sync_api import (
    Dialog,
    Page,
    TimeoutError as PlaywrightTimeoutError,
    sync_playwright,
)

TGOS_COMPARE_URL = "https://www.tgos.tw/TGOS/Addr/Compare"
DEFAULT_CRS = "EPSG:4326"
DAILY_LIMIT = 10000
CDP_PORT = 9333
CDP_URL = f"http://127.0.0.1:{CDP_PORT}"
PLACEHOLDER_KEYS = {"", "請填入你的APIKEY", "YOUR_APIKEY", "your_apikey"}

BASE_DIR = (
    Path(sys.executable).resolve().parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parent
)
RESOURCE_DIR = Path(getattr(sys, "_MEIPASS", BASE_DIR))
DEFAULT_ENV_PATH = BASE_DIR / ".env"
SCREENSHOT_DIR = BASE_DIR / "screenshots"
BROWSER_PROFILE_DIR = BASE_DIR / ".chrome_profile"
ICON_PATH = RESOURCE_DIR / "assets" / "app_icon.ico"

LOGIN_TRIGGER_SELECTOR = 'a[href="#logonModal"]'
NAVBAR_MARKER_SELECTOR = 'a[href="#announcementModal"], a[href="/TGOS/Index"]'
ERROR_KEYWORDS = ("請先登入", "錯誤", "失敗", "無效", "格式不符", "超過")


@dataclass
class CsvValidationResult:
    path: Path
    row_count: int
    encoding: str
    warning: Optional[str] = None


@dataclass
class UploadResult:
    success: bool
    dry_run: bool
    message: str
    dialog_messages: list[str] = field(default_factory=list)
    screenshots: list[Path] = field(default_factory=list)


def load_api_key(env_path: Path = DEFAULT_ENV_PATH) -> tuple[str, Optional[str]]:
    """從 .env 讀取 TGOS_APIKEY，回傳 (api_key, error_message)。"""
    if not env_path.exists():
        return "", f"找不到設定檔：{env_path.name}，請先建立並填入 TGOS_APIKEY。"

    values = dotenv_values(env_path)
    api_key = (values.get("TGOS_APIKEY") or os.getenv("TGOS_APIKEY") or "").strip()

    if not api_key or api_key in PLACEHOLDER_KEYS:
        return "", "尚未設定有效的 TGOS_APIKEY，請開啟 .env 檔案填入您的真實 APIKEY。"

    return api_key, None


def mask_api_key(api_key: str) -> str:
    if len(api_key) <= 8:
        return "*" * len(api_key)
    return f"{api_key[:4]}{'*' * (len(api_key) - 8)}{api_key[-4:]}"


def validate_csv(csv_path: str | Path) -> CsvValidationResult:
    """驗證門牌 CSV 檔案格式與筆數。"""
    path = Path(csv_path).resolve()
    if not path.exists() or not path.is_file():
        raise ValueError(f"找不到檔案：{path}")
    if path.suffix.lower() != ".csv":
        raise ValueError("門牌檔案必須為 .csv 格式。")

    last_error: Optional[Exception] = None
    for enc in ("utf-8-sig", "utf-8", "cp950", "big5"):
        try:
            with path.open("r", encoding=enc, newline="") as f:
                reader = csv.reader(f)
                header = next(reader, None)
                if not header:
                    raise ValueError("CSV 檔案為空，沒有標題列。")

                normalized_header = [col.strip() for col in header]
                if "id" not in normalized_header or "Address" not in normalized_header:
                    raise ValueError(
                        f"CSV 標題列須包含 id 與 Address（目前標題：{', '.join(normalized_header)}）。"
                    )

                row_count = sum(1 for row in reader if any(cell.strip() for cell in row))
                if row_count == 0:
                    raise ValueError("CSV 檔案沒有任何地址資料列。")

                warning = None
                if row_count > DAILY_LIMIT:
                    warning = f"檔案共有 {row_count:,} 筆資料，超過 TGOS 每日 {DAILY_LIMIT:,} 筆上限。"

                return CsvValidationResult(
                    path=path,
                    row_count=row_count,
                    encoding=enc,
                    warning=warning,
                )
        except UnicodeDecodeError as e:
            last_error = e
            continue

    raise ValueError(f"無法解析 CSV 編碼（建議存為 UTF-8）：{last_error}")


def _find_browser_executable() -> Path:
    candidates = [
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
        Path(os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe")),
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    ]
    for path in candidates:
        if path.exists():
            return path

    for name in ("chrome", "msedge"):
        found = shutil.which(name)
        if found:
            return Path(found)

    raise RuntimeError("找不到系統安裝的 Chrome 或 Edge 瀏覽器。")


def _is_cdp_ready(port: int = CDP_PORT) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/version", timeout=1.0) as resp:
            return resp.status == 200
    except (urllib.error.URLError, TimeoutError, OSError):
        return False


def _wait_for_cdp(port: int = CDP_PORT, timeout_seconds: float = 15.0) -> bool:
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        if _is_cdp_ready(port):
            return True
        time.sleep(0.3)
    return False


def _dismiss_cookie_banner(page: Page) -> None:
    cookie_btn = page.locator("button:has-text('同意')")
    if cookie_btn.count() > 0:
        try:
            if cookie_btn.first.is_visible():
                cookie_btn.first.click(timeout=2000)
        except PlaywrightTimeoutError:
            pass


def _is_logged_in(page: Page) -> bool:
    """檢查目前 TGOS 頁面是否已完成登入。"""
    try:
        if page.is_closed():
            return False
        url = (page.url or "").lower()
        if "tgos.tw" not in url:
            return False
        if any(k in url for k in ("oauth", "externallogin", "signin", "callback")):
            return False

        navbar = page.locator(NAVBAR_MARKER_SELECTOR)
        if navbar.count() == 0 or not navbar.first.is_visible():
            return False

        modal = page.locator("#logonModal")
        if modal.count() > 0 and modal.first.is_visible():
            return False

        login_btn = page.locator(LOGIN_TRIGGER_SELECTOR)
        if login_btn.count() > 0 and login_btn.first.is_visible():
            return False

        return True
    except Exception:
        return False


def _read_visible_modal_text(page: Page) -> str:
    """讀取目前可見的 Bootstrap / Bootbox / SweetAlert 彈窗文字，並移除關閉符號 ×。"""
    for selector in (
        ".modal.show .modal-body",
        ".swal2-popup:visible",
        ".alert:visible",
    ):
        loc = page.locator(selector)
        if loc.count() > 0:
            try:
                if loc.first.is_visible():
                    raw = loc.first.inner_text(timeout=1000).strip()
                    lines = [
                        line.strip()
                        for line in raw.splitlines()
                        if line.strip() not in ("", "×", "✕")
                    ]
                    return " ".join(lines)
            except PlaywrightTimeoutError:
                pass
    return ""


def _click_visible_modal_confirm(page: Page) -> bool:
    """點擊目前可見彈窗中的「確定」按鈕。"""
    for selector in (
        ".modal.show button:has-text('確定')",
        ".modal.show .btn-primary",
        ".swal2-popup:visible button.swal2-confirm",
    ):
        btn = page.locator(selector)
        if btn.count() > 0:
            try:
                if btn.first.is_visible():
                    btn.first.click(timeout=3000)
                    return True
            except PlaywrightTimeoutError:
                pass
    return False


def _wait_for_modal_text(
    page: Page,
    *,
    exclude_text: str = "",
    timeout_seconds: float = 25.0,
) -> str:
    """等待彈窗出現且文字與 exclude_text 不同。"""
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        text = _read_visible_modal_text(page)
        if text and text != exclude_text:
            return text
        page.wait_for_timeout(300)
    return ""
def _pick_tgos_page(context) -> Page:
    open_pages = [p for p in context.pages if not p.is_closed()]
    for p in open_pages:
        if "tgos.tw" in (p.url or "").lower():
            return p
    return open_pages[0] if open_pages else context.new_page()


class TgosBrowserSession:
    """以本機「一般正常 Chrome」啟動獨立設定檔視窗（開啟本機 CDP 埠 9222）：
    - 不帶 Playwright 自動化旗標（--no-sandbox / --enable-automation），Google 帳號登入正常運作。
    - 登入後不關閉視窗；上傳時透過 Playwright connect_over_cdp 連線到同一個視窗自動填表並上傳。
    """

    def __init__(
        self,
        log_cb: Optional[Callable[[str], None]] = None,
        cdp_port: int = CDP_PORT,
    ) -> None:
        self._log_cb = log_cb
        self._cdp_port = cdp_port
        self._cdp_url = f"http://127.0.0.1:{cdp_port}"
        self._proc: Optional[subprocess.Popen[bytes]] = None

    def _log(self, msg: str) -> None:
        if self._log_cb:
            self._log_cb(msg)
        else:
            print(msg)

    def ensure_chrome_running(self) -> bool:
        """確保正常 Chrome 已於 CDP 埠啟動。回傳 True 表示本次新啟動，False 表示沿用既有視窗。"""
        if _is_cdp_ready(self._cdp_port):
            self._log(f"偵測到瀏覽器已在執行中（埠 {self._cdp_port}），將直接沿用同一個視窗。")
            return False

        exe = _find_browser_executable()
        BROWSER_PROFILE_DIR.mkdir(parents=True, exist_ok=True)
        cmd = [
            str(exe),
            f"--remote-debugging-port={self._cdp_port}",
            f"--user-data-dir={BROWSER_PROFILE_DIR}",
            "--no-first-run",
            "--no-default-browser-check",
            TGOS_COMPARE_URL,
        ]
        self._log(f"啟動一般正常瀏覽器：{exe.name}（埠 {self._cdp_port}）...")
        self._proc = subprocess.Popen(cmd)

        if not _wait_for_cdp(self._cdp_port, timeout_seconds=15.0):
            raise RuntimeError(
                f"無法連線至瀏覽器除錯埠 {self._cdp_port}，請確認埠位未被其他程式佔用。"
            )
        return True

    def open_for_login(self) -> tuple[bool, str]:
        """開啟一般正常 Chrome 至 TGOS 頁面讓使用者完成 Google / 會員登入（絕不自動關閉視窗）。"""
        newly_started = self.ensure_chrome_running()

        # 稍微等待頁面載入後，檢查是否已登入
        if newly_started:
            time.sleep(2.0)

        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp(self._cdp_url)
            try:
                context = browser.contexts[0]
                page = _pick_tgos_page(context)
                if "tgos.tw" not in (page.url or "").lower():
                    page.goto(TGOS_COMPARE_URL, wait_until="domcontentloaded", timeout=30000)
                    page.wait_for_timeout(1200)
                _dismiss_cookie_banner(page)
                try:
                    page.bring_to_front()
                except Exception:
                    pass

                if _is_logged_in(page):
                    self._log("此 Chrome 視窗目前已是 TGOS 會員登入狀態，視窗保持開啟。")
                    return True, "此瀏覽器視窗目前已登入 TGOS 會員，您可以直接點選「2. 開始上傳並進行批次比對」。"

                # 幫使用者點開右上角登入視窗，隨即斷開 CDP 連線讓使用者在純淨正常 Chrome 完成 Google 登入
                try:
                    login_btn = page.locator(LOGIN_TRIGGER_SELECTOR)
                    if login_btn.count() > 0 and login_btn.first.is_visible():
                        login_btn.first.click(timeout=3000)
                except Exception:
                    pass

                self._log("已開啟正常 Chrome 與 TGOS 登入視窗（不會關閉）。請完成 Google 登入後，再按「2. 開始上傳並進行批次比對」。")
                return False, (
                    "已啟動一般正常 Chrome 並開啟 TGOS 登入視窗（視窗不會關閉）。\n\n"
                    "請直接在該 Chrome 視窗完成 Google 或會員帳號登入；"
                    "登入成功回到 TGOS 畫面後，再按「2. 開始上傳並進行批次比對」，工具會直接沿用原視窗上傳！"
                )
            finally:
                browser.close()

    def check_logged_in(self) -> bool:
        if not _is_cdp_ready(self._cdp_port):
            return False
        with sync_playwright() as p:
            browser = p.chromium.connect_over_cdp(self._cdp_url)
            try:
                context = browser.contexts[0]
                page = _pick_tgos_page(context)
                return _is_logged_in(page)
            finally:
                browser.close()

    def upload_csv(
        self,
        api_key: str,
        csv_path: str | Path,
        *,
        crs: str = DEFAULT_CRS,
        dry_run: bool = False,
    ) -> UploadResult:
        """透過 CDP 連線到使用者已開啟並登入的同一個 Chrome 視窗，自動填表並上傳 CSV。"""
        validation = validate_csv(csv_path)
        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        screenshots: list[Path] = []
        dialog_messages: list[str] = []

        self._log(
            f"準備上傳檔案：{validation.path.name}（共 {validation.row_count:,} 筆，編碼：{validation.encoding}）"
        )
        if validation.warning:
            self._log(f"注意：{validation.warning}")

        self.ensure_chrome_running()

        with sync_playwright() as p:
            self._log("連線至已開啟的 Chrome 視窗...")
            browser = p.chromium.connect_over_cdp(self._cdp_url)
            try:
                context = browser.contexts[0]
                page = _pick_tgos_page(context)
                try:
                    page.bring_to_front()
                except Exception:
                    pass

                if "/addr/compare" not in (page.url or "").lower():
                    self._log(f"切換至 {TGOS_COMPARE_URL} ...")
                    page.goto(TGOS_COMPARE_URL, wait_until="domcontentloaded", timeout=30000)
                page.wait_for_selector("#addrCompareFrom", timeout=20000)
                _dismiss_cookie_banner(page)

                def handle_dialog(dialog: Dialog) -> None:
                    msg = dialog.message
                    dialog_messages.append(msg)
                    self._log(f"網頁彈出訊息：{msg}")
                    dialog.accept()

                page.on("dialog", handle_dialog)
                try:
                    # 1. 填入 APIKEY
                    self._log("填入 APIKEY...")
                    page.locator("#apikey").fill(api_key)

                    # 2. 選擇坐標系統 (EPSG:4326 國際通用)
                    self._log(f"選擇坐標系統：{crs}（國際通用）...")
                    page.locator("#crsInput").select_option(crs)

                    # 3. 掛載門牌 CSV 檔案
                    self._log(f"掛載門牌檔案：{validation.path}")
                    page.locator("#addrCsvFile").set_input_files(str(validation.path))

                    # 其他欄位維持網頁預設值
                    self._log("其餘比對參數維持網頁預設值。")

                    page.locator("#addrCompareFrom").scroll_into_view_if_needed()
                    pre_shot = SCREENSHOT_DIR / f"tgos_pre_submit_{timestamp}.png"
                    page.screenshot(path=str(pre_shot), full_page=True)
                    screenshots.append(pre_shot)
                    self._log(f"已儲存填表確認截圖：{pre_shot.name}")

                    if dry_run:
                        self._log("【測試模式】已完成填表與截圖，未點擊「進行批次比對」（原 Chrome 視窗保持開啟）。")
                        return UploadResult(
                            success=True,
                            dry_run=True,
                            message="測試模式完成：已利用原 Chrome 視窗填入 APIKEY、坐標系統 (EPSG:4326) 並掛載 CSV，未送出表單。",
                            dialog_messages=dialog_messages,
                            screenshots=screenshots,
                        )

                    # 4. 點擊「進行批次比對」
                    submit_btn = page.locator("#addrCompareFrom button[type='submit']")
                    submit_btn.scroll_into_view_if_needed()
                    self._log("點擊「進行批次比對」送出表單...")
                    submit_btn.click()

                    extra_notices: list[str] = []

                    # 步驟一：偵測並自動按「確定」處理上傳前確認彈窗
                    first_modal_text = _wait_for_modal_text(page, timeout_seconds=10.0)
                    if first_modal_text:
                        if "確定要開始上傳" in first_modal_text or "請再次確認" in first_modal_text:
                            self._log(f"【確認彈窗】{first_modal_text}")
                            if _click_visible_modal_confirm(page):
                                self._log("已自動點擊「確定」開始上傳門牌檔案，等待 TGOS 回應...")
                            # 步驟二：等待上傳完成後的結果通知彈窗
                            second_modal_text = _wait_for_modal_text(
                                page,
                                exclude_text=first_modal_text,
                                timeout_seconds=30.0,
                            )
                            result_shot = SCREENSHOT_DIR / f"tgos_result_{timestamp}.png"
                            page.screenshot(path=str(result_shot), full_page=True)
                            screenshots.append(result_shot)
                            self._log(f"已儲存送出結果截圖：{result_shot.name}")

                            if second_modal_text:
                                extra_notices.append(second_modal_text)
                                self._log(f"【TGOS 回傳結果】{second_modal_text}")
                                if _click_visible_modal_confirm(page):
                                    self._log("已自動點擊結果彈窗「確定」。")
                        else:
                            # 直接跳出錯誤或結果彈窗（例如未登入或格式錯誤）
                            extra_notices.append(first_modal_text)
                            result_shot = SCREENSHOT_DIR / f"tgos_result_{timestamp}.png"
                            page.screenshot(path=str(result_shot), full_page=True)
                            screenshots.append(result_shot)
                            self._log(f"已儲存送出結果截圖：{result_shot.name}")
                            self._log(f"【TGOS 提示訊息】{first_modal_text}")
                            if _click_visible_modal_confirm(page):
                                self._log("已自動點擊彈窗「確定」。")
                    else:
                        page.wait_for_timeout(2000)
                        result_shot = SCREENSHOT_DIR / f"tgos_result_{timestamp}.png"
                        page.screenshot(path=str(result_shot), full_page=True)
                        screenshots.append(result_shot)
                        self._log(f"已儲存送出結果截圖：{result_shot.name}")

                    self._log("操作完成，原 Chrome 視窗保持開啟供您檢視或繼續上傳。")
                    combined_msgs = dialog_messages + extra_notices
                    summary = (
                        " | ".join(combined_msgs)
                        if combined_msgs
                        else "已送出批次比對請求，請查看截圖與系統通知信件。"
                    )
                    has_error = any(kw in summary for kw in ERROR_KEYWORDS)
                    return UploadResult(
                        success=not has_error,
                        dry_run=False,
                        message=summary,
                        dialog_messages=combined_msgs,
                        screenshots=screenshots,
                    )
                finally:
                    page.remove_listener("dialog", handle_dialog)
            finally:
                # 僅中斷 CDP 連線，不會關閉外部啟動的正常 Chrome 視窗
                browser.close()

    def close_browser(self) -> None:
        """關閉由本工具啟動的 Chrome 視窗。"""
        if self._proc is not None and self._proc.poll() is None:
            self._log("關閉瀏覽器視窗...")
            self._proc.terminate()
            try:
                self._proc.wait(timeout=3.0)
            except subprocess.TimeoutExpired:
                self._proc.kill()
            self._proc = None
        elif _is_cdp_ready(self._cdp_port):
            # 若是先前啟動遺留的視窗，透過 CDP 關閉其分頁
            try:
                with sync_playwright() as p:
                    browser = p.chromium.connect_over_cdp(self._cdp_url)
                    for ctx in browser.contexts:
                        for page in list(ctx.pages):
                            try:
                                page.close()
                            except Exception:
                                pass
                    browser.close()
                self._log("已關閉瀏覽器視窗。")
            except Exception:
                pass

    def shutdown(self) -> None:
        """關閉工具時不強制殺掉使用者可能正在檢視的 Chrome（可自行關閉或按「關閉瀏覽器」）。"""
        pass


def _cli() -> int:
    parser = argparse.ArgumentParser(description="TGOS 批次門牌地址自動上傳工具（正常 Chrome CDP 模式）")
    parser.add_argument("csv_file", help="要上傳的門牌 .csv 檔案路徑")
    parser.add_argument("--dry-run", action="store_true", help="僅填表與截圖，不實際送出")
    parser.add_argument(
        "--allow-placeholder-key",
        action="store_true",
        help="僅供測試：搭配 --dry-run 時允許使用佔位測試 APIKEY",
    )
    parser.add_argument("--close-after", action="store_true", help="執行完畢後關閉測試用瀏覽器")
    args = parser.parse_args()

    api_key, err = load_api_key()
    if err:
        if args.dry_run and args.allow_placeholder_key:
            api_key = "DRY_RUN_TEST_APIKEY"
        else:
            print(f"[錯誤] {err}")
            return 1

    session = TgosBrowserSession()
    try:
        result = session.upload_csv(
            api_key=api_key,
            csv_path=args.csv_file,
            dry_run=args.dry_run,
        )
        print(f"[{'完成' if result.success else '失敗'}] {result.message}")
        return 0 if result.success else 1
    finally:
        if args.close_after:
            session.close_browser()


if __name__ == "__main__":
    raise SystemExit(_cli())
