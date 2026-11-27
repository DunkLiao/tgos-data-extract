from __future__ import annotations

from datetime import datetime
import ctypes
import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

from tgos_uploader import (
    BASE_DIR,
    DEFAULT_CRS,
    DEFAULT_ENV_PATH,
    ICON_PATH,
    SCREENSHOT_DIR,
    TgosBrowserSession,
    load_api_key,
    mask_api_key,
    validate_csv,
)


class TgosUploaderApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("TGOS 批次門牌地址自動上傳工具")
        self.root.geometry("760x590")
        self.root.minsize(660, 520)

        self.api_key: str = ""
        self.selected_csv = tk.StringVar(value="")
        self.api_status_var = tk.StringVar(value="檢查中...")
        self.csv_status_var = tk.StringVar(value="尚未選擇檔案")
        self.dry_run_var = tk.BooleanVar(value=False)
        self.is_running = False

        self.session = TgosBrowserSession(log_cb=self._append_log)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        self._build_ui()
        self._refresh_env()

        default_csv = BASE_DIR / "Address_100.csv"
        if default_csv.exists():
            self._set_csv_path(str(default_csv))

    def _build_ui(self) -> None:
        main = ttk.Frame(self.root, padding=16)
        main.pack(fill=tk.BOTH, expand=True)

        title_lbl = ttk.Label(
            main,
            text="TGOS 批次門牌地址比對 — 自動上傳工具",
            font=("Microsoft JhengHei UI", 14, "bold"),
        )
        title_lbl.pack(anchor=tk.W, pady=(0, 12))

        # 1. APIKEY (.env) 區塊
        env_frame = ttk.LabelFrame(main, text=" 1. APIKEY 設定（讀取自 .env） ", padding=10)
        env_frame.pack(fill=tk.X, pady=(0, 10))

        self.api_status_lbl = ttk.Label(
            env_frame, textvariable=self.api_status_var, font=("Microsoft JhengHei UI", 10)
        )
        self.api_status_lbl.pack(side=tk.LEFT, fill=tk.X, expand=True)

        ttk.Button(env_frame, text="開啟 .env", command=self._open_env_file).pack(
            side=tk.RIGHT, padx=(6, 0)
        )
        ttk.Button(env_frame, text="重新讀取", command=self._refresh_env).pack(side=tk.RIGHT)

        # 2. 門牌 CSV 檔案選擇區塊
        csv_frame = ttk.LabelFrame(main, text=" 2. 選擇門牌 CSV 檔案 ", padding=10)
        csv_frame.pack(fill=tk.X, pady=(0, 10))

        csv_row = ttk.Frame(csv_frame)
        csv_row.pack(fill=tk.X)

        csv_entry = ttk.Entry(csv_row, textvariable=self.selected_csv, state="readonly")
        csv_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))

        self.choose_btn = ttk.Button(csv_row, text="選擇 CSV 檔案...", command=self._choose_csv)
        self.choose_btn.pack(side=tk.RIGHT)

        self.csv_status_lbl = ttk.Label(
            csv_frame, textvariable=self.csv_status_var, font=("Microsoft JhengHei UI", 9)
        )
        self.csv_status_lbl.pack(anchor=tk.W, pady=(6, 0))

        # 3. 參數與操作流程摘要區塊
        cfg_frame = ttk.LabelFrame(main, text=" 3. 上傳參數與操作說明 ", padding=10)
        cfg_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(
            cfg_frame,
            text=f"• 坐標系統：{DEFAULT_CRS} (WGS84) 國際通用 ｜ 比對規則：維持網頁預設值\n"
            "• 使用步驟：先按「開啟瀏覽器並登入」→ 在瀏覽器完成 Google / 會員登入（視窗不會關閉）→ 再按「開始上傳並進行批次比對」直接沿用原視窗上傳。",
            justify=tk.LEFT,
            font=("Microsoft JhengHei UI", 9),
        ).pack(anchor=tk.W)

        ttk.Checkbutton(
            cfg_frame,
            text="測試模式（僅自動填表與截圖，不按下「進行批次比對」送出）",
            variable=self.dry_run_var,
        ).pack(anchor=tk.W, pady=(8, 0))

        # 操作按鈕列
        action_row = ttk.Frame(main)
        action_row.pack(fill=tk.X, pady=(2, 10))

        self.login_btn = ttk.Button(
            action_row,
            text="1. 開啟瀏覽器並登入",
            command=self._start_open_browser,
        )
        self.login_btn.pack(side=tk.LEFT, ipadx=8, ipady=4)

        self.upload_btn = ttk.Button(
            action_row,
            text="2. 開始上傳並進行批次比對",
            command=self._start_upload,
        )
        self.upload_btn.pack(side=tk.LEFT, padx=(8, 0), ipadx=12, ipady=4)

        self.close_browser_btn = ttk.Button(
            action_row,
            text="關閉瀏覽器",
            command=self._close_browser,
        )
        self.close_browser_btn.pack(side=tk.LEFT, padx=(8, 0), ipady=4)

        ttk.Button(
            action_row,
            text="開啟截圖資料夾",
            command=self._open_screenshots_dir,
        ).pack(side=tk.RIGHT, ipady=4)

        # 執行日誌區塊
        log_frame = ttk.LabelFrame(main, text=" 執行日誌 ", padding=8)
        log_frame.pack(fill=tk.BOTH, expand=True)

        self.log_box = scrolledtext.ScrolledText(
            log_frame,
            height=10,
            state=tk.DISABLED,
            font=("Consolas", 9),
            wrap=tk.WORD,
        )
        self.log_box.pack(fill=tk.BOTH, expand=True)

    def _append_log(self, message: str) -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}] {message}\n"

        def _write() -> None:
            self.log_box.configure(state=tk.NORMAL)
            self.log_box.insert(tk.END, line)
            self.log_box.see(tk.END)
            self.log_box.configure(state=tk.DISABLED)

        self.root.after(0, _write)

    def _refresh_env(self) -> None:
        api_key, err = load_api_key(DEFAULT_ENV_PATH)
        self.api_key = api_key
        if err:
            self.api_status_var.set(f"未就緒：{err}")
            self.api_status_lbl.configure(foreground="#b91c1c")
        else:
            self.api_status_var.set(f"已讀取 .env（TGOS_APIKEY = {mask_api_key(api_key)}）")
            self.api_status_lbl.configure(foreground="#15803d")

    def _open_env_file(self) -> None:
        if not DEFAULT_ENV_PATH.exists():
            DEFAULT_ENV_PATH.write_text("TGOS_APIKEY=請填入你的APIKEY\n", encoding="utf-8")
        os.startfile(str(DEFAULT_ENV_PATH))

    def _open_screenshots_dir(self) -> None:
        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        os.startfile(str(SCREENSHOT_DIR))

    def _choose_csv(self) -> None:
        file_path = filedialog.askopenfilename(
            title="選擇門牌 CSV 檔案",
            initialdir=str(BASE_DIR),
            filetypes=[("CSV 檔案", "*.csv"), ("所有檔案", "*.*")],
        )
        if file_path:
            self._set_csv_path(file_path)

    def _set_csv_path(self, file_path: str) -> None:
        self.selected_csv.set(file_path)
        try:
            res = validate_csv(file_path)
            msg = f"格式正確：共 {res.row_count:,} 筆地址資料（編碼：{res.encoding}）"
            if res.warning:
                msg += f" ｜ 注意：{res.warning}"
                self.csv_status_lbl.configure(foreground="#b45309")
            else:
                self.csv_status_lbl.configure(foreground="#15803d")
            self.csv_status_var.set(msg)
        except ValueError as e:
            self.csv_status_var.set(f"格式錯誤：{e}")
            self.csv_status_lbl.configure(foreground="#b91c1c")

    def _set_busy(self, busy: bool) -> None:
        self.is_running = busy
        state = tk.DISABLED if busy else tk.NORMAL
        self.upload_btn.configure(state=state)
        self.login_btn.configure(state=state)
        self.close_browser_btn.configure(state=state)
        self.choose_btn.configure(state=state)

    def _start_open_browser(self) -> None:
        if self.is_running:
            return
        self._set_busy(True)
        self._append_log("=" * 45)
        self._append_log("正在開啟 TGOS 瀏覽器視窗...")
        threading.Thread(target=self._open_browser_worker, daemon=True).start()

    def _open_browser_worker(self) -> None:
        try:
            already_logged_in, msg = self.session.open_for_login()
            title = "已登入 TGOS" if already_logged_in else "請在瀏覽器完成登入"
            self.root.after(0, lambda: messagebox.showinfo(title, msg))
        except Exception as e:
            err_msg = f"開啟瀏覽器失敗：{e}"
            self._append_log(err_msg)
            self.root.after(0, lambda: messagebox.showerror("開啟失敗", err_msg))
        finally:
            self.root.after(0, lambda: self._set_busy(False))

    def _close_browser(self) -> None:
        if self.is_running:
            return
        self._set_busy(True)
        threading.Thread(target=self._close_browser_worker, daemon=True).start()

    def _close_browser_worker(self) -> None:
        try:
            self.session.close_browser()
        finally:
            self.root.after(0, lambda: self._set_busy(False))

    def _start_upload(self) -> None:
        if self.is_running:
            return

        self._refresh_env()
        dry_run = self.dry_run_var.get()

        if not self.api_key:
            if dry_run:
                api_key_to_use = "DRY_RUN_TEST_APIKEY"
                self._append_log("測試模式：尚未設定真實 APIKEY，改以暫時測試字串填入。")
            else:
                messagebox.showerror(
                    "缺少 APIKEY",
                    "請先點選「開啟 .env」填入您的真實 TGOS_APIKEY，存檔後按「重新讀取」。",
                )
                return
        else:
            api_key_to_use = self.api_key

        csv_path = self.selected_csv.get().strip()
        if not csv_path:
            messagebox.showwarning("尚未選擇檔案", "請先選擇要上傳的門牌 CSV 檔案。")
            return

        try:
            validate_csv(csv_path)
        except ValueError as e:
            messagebox.showerror("CSV 檔案驗證失敗", str(e))
            return

        self._set_busy(True)
        self._append_log("=" * 45)
        self._append_log("準備利用原瀏覽器視窗執行上傳...")

        threading.Thread(
            target=self._upload_worker,
            args=(api_key_to_use, csv_path, dry_run),
            daemon=True,
        ).start()

    def _ask_login_confirm_on_main_thread(self) -> bool:
        done = threading.Event()
        answer = {"ok": False}

        def _prompt() -> None:
            answer["ok"] = messagebox.askokcancel(
                "等待完成會員登入",
                "尚未偵測到 TGOS 會員登入狀態，已為您開啟瀏覽器與登入視窗（不會自動關閉）。\n\n"
                "請在瀏覽器中完成 Google 或會員帳號登入，確認回到 TGOS 畫面後，再按「確定」直接利用同一個視窗上傳檔案。",
            )
            done.set()

        self.root.after(0, _prompt)
        done.wait()
        return answer["ok"]

    def _upload_worker(self, api_key: str, csv_path: str, dry_run: bool) -> None:
        try:
            if not dry_run and not self.session.check_logged_in():
                already_logged_in, _ = self.session.open_for_login()
                if not already_logged_in:
                    proceed = self._ask_login_confirm_on_main_thread()
                    if not proceed:
                        self._append_log("已取消本次上傳（瀏覽器視窗保持開啟）。")
                        return

            result = self.session.upload_csv(
                api_key=api_key,
                csv_path=csv_path,
                crs=DEFAULT_CRS,
                dry_run=dry_run,
            )
            if result.success:
                self._append_log("---------- 執行結果 ----------")
                self._append_log(f"狀態：{'測試模式完成' if dry_run else '上傳成功'}")
                self._append_log(f"訊息：{result.message}")
                self._append_log("------------------------------")
            else:
                self._append_log("---------- 執行結果 ----------")
                self._append_log("狀態：上傳未成功")
                self._append_log(f"訊息：{result.message}")
                self._append_log("------------------------------")
                self.root.after(
                    0,
                    lambda: messagebox.showwarning("上傳未成功", result.message),
                )
        except Exception as e:
            err_msg = f"執行失敗：{e}"
            self._append_log(err_msg)
            self.root.after(0, lambda: messagebox.showerror("上傳失敗", err_msg))
        finally:
            self.root.after(0, lambda: self._set_busy(False))

    def _on_close(self) -> None:
        try:
            self.session.shutdown()
        finally:
            self.root.destroy()


def main() -> None:
    # 設定 Windows 工作列獨立 AppID，確保自訂圖示正確顯示於工作列
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "tgos.batch.address.uploader"
        )
    except Exception:
        pass

    root = tk.Tk()
    if ICON_PATH.exists():
        try:
            root.iconbitmap(str(ICON_PATH))
        except tk.TclError:
            pass
    try:
        ttk.Style().theme_use("vista")
    except tk.TclError:
        pass
    TgosUploaderApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
