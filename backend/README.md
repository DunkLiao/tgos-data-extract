# TGOS 回覆信件自動擷取與解析（backend）

自動從 **Gmail（IMAP）** 或 **本機傳統版桌面 Outlook（Classic Outlook / COM）** 搜尋 TGOS 批次地址定位結果通知信 → 從信件內文擷取下載連結 → 下載成果 CSV 並另存新檔 → 解析 → 輸出 CSV / JSON / 統計摘要 → 寫入 SQLite / Access。

## 安裝

```powershell
cd backend
pip install -r requirements.txt
copy .env.example .env
```

## 收信來源設定（Gmail / 本機 Classic Outlook 二選一）

- **方式 1：Gmail（IMAP，預設 `MAIL_SOURCE=gmail`）**
  1. Google 帳號 → 安全性 → 開啟「兩步驟驗證」
  2. 搜尋「應用程式密碼」，建立一組 16 碼密碼
  3. 填入 `.env` 的 `GMAIL_EMAIL` 與 `GMAIL_APP_PASSWORD`（空白會自動忽略）
  4. Gmail 設定 → 轉寄和 POP/IMAP → 確認已啟用 IMAP
- **方式 2：本機傳統版 Outlook（`MAIL_SOURCE=outlook`）**
  1. 需使用 **Outlook (classic)**（新版 New Outlook for Windows 不支援本機 COM 自動化）
  2. 免填密碼，直接沿用本機 Outlook 已登入之信箱；可選填 `OUTLOOK_ACCOUNT`（留空為預設信箱）與 `OUTLOOK_FOLDER`（預設 `INBOX`，亦支援 `收件匣/TGOS` 等子資料夾路徑）
  3. 搜尋條件 `GMAIL_SEARCH_FROM`、`GMAIL_SUBJECT_KEYWORD`、`GMAIL_LOOKBACK_DAYS`、`GMAIL_ONLY_UNSEEN`、`GMAIL_MARK_AS_READ` 與 Gmail 共用
  4. 本工具與 Outlook 的執行權限須一致（皆為一般使用者權限）

## 圖形介面（TTK）

可操作全部功能：收信來源切換（Gmail / 本機 Classic Outlook）、預覽 / 單次同步 / 定時輪詢、偵測本機 Outlook 信箱、本機 CSV 解析、SQLite → Access 同步、資料庫檢視（含候選座標明細）、`.env` 設定編輯。

```powershell
start_ui.bat            # 雙擊亦可
python app.py
python main.py --gui
```

## 免安裝執行檔

已建置單一免安裝執行檔 `dist\TGOS_Result_Extractor.exe`（內含圖示與 `.env.example`），可單獨複製到任意資料夾執行；`.env` 與 `data\` 會自動建立於執行檔同層目錄。

如需重新打包：

```powershell
build_exe.bat
```

## 使用方式

```powershell
# 只解析本機已下載的成果檔（不需收信設定；本專案未隨附 CSV，請替換為實際檔案路徑）
python main.py --parse-file path\to\your_tgos_result.csv

# 預覽會處理哪些信件與連結（不下載、不寫入）
python main.py --dry-run

# 執行一次完整流程
python main.py --once

# 定時輪詢（預設每 300 秒）
python main.py --watch --interval 300

# 臨時切換本機 Outlook 預覽或執行同步
python main.py --dry-run --source outlook
python main.py --once --source outlook

# 強制重新處理已處理過的信件
python main.py --once --force
```

## 輸出

| 路徑 | 內容 |
| --- | --- |
| `data/emails/` | 原始信件（Gmail 為 `.eml`，Outlook 為 `.msg`）與 `metadata.json` |
| `data/downloads/` | 從超連結下載的原始 CSV（`{時間}_{job_id}_{檔名}`） |
| `data/parsed/` | `*_parsed.csv`、`*_parsed.json`、`*_summary.json` |
| `data/tgos_results.db` | SQLite（`email_runs`、`address_results`、`address_candidates`） |
| `data/state.json` | 已處理紀錄（防重複） |

## 資料庫輸出（SQLite + Access 同時寫入）

結果會同時寫入 `data/tgos_results.db`（SQLite）與 `data/tgos_results.accdb`（Microsoft Access，自動建立），三張表結構相同：`email_runs`、`address_results`、`address_candidates`。

`.env` 開關：`SQLITE_ENABLED`、`ACCESS_ENABLED`、`ACCESS_DB_PATH`（預設皆啟用）。

```powershell
# 把現有 SQLite 內所有批次同步匯入 Access（可重複執行，不會產生重複資料）
python main.py --sync-to-access
```

Access 注意事項：
- 需 Windows + 64-bit「Microsoft Access Driver (*.mdb, *.accdb)」ODBC 驅動（位元數須與 Python 相同）、`pyodbc`、`pywin32`
- 程式寫入時請勿以獨佔模式開啟 `.accdb`，否則會提示資料庫被鎖定

## 比對狀態

- `matched`：單一候選
- `multiple`：多筆候選（以 `;` 分隔），主座標取第 1 筆，完整候選保留於 JSON / SQLite
- `not_found`：找不到指定的門牌地址

## 測試

```powershell
pytest -v
```
