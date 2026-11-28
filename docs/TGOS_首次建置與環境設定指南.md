# TGOS 首次建置與環境設定指南

本指南說明第一次使用 **TGOS 批次門牌地址定位自動化工具組** 時，如何準備作業系統與軟體環境、選擇免安裝執行檔或 Python 原始碼方式建置、設定 `.env` 參數、準備第一份門牌 CSV 檔案，以及進行首次試跑與驗證。

---

## 使用方式總覽

本專案提供兩種使用方式，請依需求擇一：

| 使用方式 | 適用對象 | 優點與特性 |
| --- | --- | --- |
| **方式 A：免安裝執行檔（`.exe`）** | 一般業務使用者、無開發需求環境 | 無須安裝 Python 與相依套件；直接複製 `frontend\dist\TGOS_Address_Uploader.exe` 與 `backend\dist\TGOS_Result_Extractor.exe` 即可執行。 |
| **方式 B：Python 原始碼執行** | 開發者、需 CLI 排程自動化、需修改程式或重新打包 `.exe` | 可執行完整命令列參數（`--dry-run`、`--once`、`--watch`、`--parse-file`、`--sync-to-access`）、執行 `pytest` 單元測試，以及重新建置 `.exe`。 |

---

## 步驟 1：事前準備與系統環境需求

在建置專案前，請確認本機已具備以下條件：

### 1.1 作業系統
- **Windows 10 / Windows 11**（建議 64-bit）。

### 1.2 瀏覽器（前端上傳工具必備）
- 本機須已安裝 **Google Chrome** 或 **Microsoft Edge**。
- 前端工具會依序搜尋系統預設安裝路徑與 `PATH`，並透過本機除錯埠（CDP `9333`）啟動一般正常瀏覽器（不帶自動化旗標，確保 Google 第三方登入正常運作），因此**不需要**額外執行 `playwright install chromium`。

### 1.3 TGOS 會員帳號與批次比對 APIKEY
- 須先註冊 TGOS 會員帳號，並向 TGOS 申請審核通過之「**批次門牌地址比對 APIKEY**」。

### 1.4 後端收信來源（二選一）
- **選項 1：Gmail（IMAP）**
  1. 登入 Google 帳號 →「安全性」→ 開啟「**兩步驟驗證**」。
  2. 搜尋「**應用程式密碼**」，建立一組 **16 碼應用程式密碼**（不可使用一般登入密碼）。
  3. 進入 Gmail 網頁版「設定」→「轉寄和 POP/IMAP」→ 確認已「**啟用 IMAP**」。
- **選項 2：本機傳統版 Outlook（Classic Outlook）**
  1. 須使用傳統桌面版 **Outlook (classic)**（新版 *New Outlook for Windows* 不支援本機 COM 自動化）。
  2. 免輸入帳號密碼，直接讀取本機 Outlook 已登入之信箱。
  3. **權限一致性**：本工具與 Outlook 須以相同權限層級執行（皆為一般使用者權限，切勿一邊以「系統管理員身分」執行）。

### 1.5 Microsoft Access Database Engine（選用）
- 若需將解析結果同步寫入 `.accdb` 資料庫，電腦須安裝與執行環境（Python 或 `.exe`）**相同位元數（通常為 64-bit）**的 **Microsoft Access Database Engine**，以提供 `Microsoft Access Driver (*.mdb, *.accdb)` ODBC 驅動。
- 若本機未安裝 Access 驅動或僅需使用 SQLite，可於後端 `.env` 設定 `ACCESS_ENABLED=false`（或在 GUI 中取消勾選「寫入 Access (.accdb)」）。

---

## 步驟 2：安裝與建置專案（二選一）

### 方式 A：免安裝執行檔部署（無須 Python）

1. 取得兩個已打包的執行檔：
   - 前端上傳工具：`frontend\dist\TGOS_Address_Uploader.exe`
   - 後端擷取工具：`backend\dist\TGOS_Result_Extractor.exe`
2. 建議將兩者分別放在獨立資料夾（或各自保留於原 `dist\` 目錄）。
3. 執行時檔案自動讀寫位置：
   - `TGOS_Address_Uploader.exe`：於同層目錄讀取 `.env`，並自動建立 `.chrome_profile\` 與 `screenshots\`。
   - `TGOS_Result_Extractor.exe`：於同層目錄讀取 `.env`（程式內已封裝 `.env.example`，可直接在 GUI「環境設定 (`.env`)」分頁填寫並儲存產生 `.env`），並自動建立 `data\` 目錄。

---

### 方式 B：Python 原始碼環境建置

#### 2.1 安裝 Python 3.10 以上（64-bit）
1. 至 Python 官網下載並安裝 **Python 3.10+**（建議 64-bit）。
2. 安裝精靈第一頁務必勾選 **Add python.exe to PATH**，並保留預設包含 `tcl/tk`（`tkinter` 圖形介面所需）。
3. 開啟 PowerShell 驗證 Python 版本、pip 與位元數：
   ```powershell
   python --version
   pip --version
   python -c "import struct, tkinter; print(struct.calcsize('P') * 8, 'bit')"
   ```
   預期應顯示 Python 3.10+ 與 `64 bit`，且無 `ModuleNotFoundError`。

#### 2.2 取得專案程式碼
將專案複製或解壓縮至本機工作目錄，並進入專案根目錄：
```powershell
cd path\to\tgos-data-extract
```

#### 2.3 選擇系統 Python 或虛擬環境（`.venv`）
- 本專案的 `start_ui.bat` 會直接尋找系統 `PATH` 上的 `pythonw` 或 `python` 來啟動圖形介面。
- 若習慣使用獨立虛擬環境，可於專案內建立 `.venv` 並啟用後安裝套件；之後啟動 GUI 時請先啟用 `.venv` 再執行 `python app.py`（或 `python main.py --gui`）。

#### 2.4 安裝前端套件與建立設定檔
```powershell
cd frontend
pip install -r requirements.txt
copy .env.example .env
```
`frontend/requirements.txt` 包含：
- `playwright>=1.40.0`（透過 CDP 連線控制本機 Chrome / Edge）
- `python-dotenv>=1.0.0`

> **提醒**：前端是連線至本機既有的 Chrome / Edge，**不需執行** `playwright install`。

#### 2.5 安裝後端套件與建立設定檔
```powershell
cd ..\backend
pip install -r requirements.txt
copy .env.example .env
```
`backend/requirements.txt` 包含：
- `python-dotenv>=1.0.0`
- `requests>=2.31.0`
- `pyodbc>=5.0.0`（Access ODBC 連線）
- `pywin32>=306`（Windows 專用：Classic Outlook COM 與建立 `.accdb`）
- `pytest>=8.0.0`（單元測試）

---

## 步驟 3：環境設定檔（`.env`）完整設定指南

> **安全提醒**：專案根目錄 `.gitignore` 已排除所有 `.env` 檔案，切勿將含有真實 `TGOS_APIKEY` 或 `GMAIL_APP_PASSWORD` 的 `.env` 提交至版控或公開分享。

### 3.1 前端設定：`frontend\.env`

編輯 `frontend\.env`（或在前端 GUI 點擊「**開啟 `.env`**」）：

```dotenv
TGOS_APIKEY=請填入您申請通過的真實TGOS_APIKEY
```

- 不可留空，也不可保留預設佔位字元（`請填入你的APIKEY`、`YOUR_APIKEY`、`your_apikey`）。
- 修改存檔後，於前端 GUI 點擊「**重新讀取**」，狀態文字轉為綠色即代表就緒。

### 3.2 後端設定：`backend\.env`

可直接用文字編輯器修改 `backend\.env`，或在後端 GUI 切換至「**環境設定 (`.env`)**」分頁以視覺化表單填寫並點擊「**儲存至 `.env`**」。

#### 常見設定範例 A：使用 Gmail (IMAP)
```dotenv
MAIL_SOURCE=gmail
GMAIL_IMAP_HOST=imap.gmail.com
GMAIL_IMAP_PORT=993
GMAIL_EMAIL=your_account@gmail.com
GMAIL_APP_PASSWORD=abcd efgh ijkl mnop
GMAIL_MAILBOX=INBOX
GMAIL_SEARCH_FROM=tgos99@gmail.com
GMAIL_SUBJECT_KEYWORD=全國門牌地址定位服務-批次地址定位服務結果通知信
GMAIL_LOOKBACK_DAYS=14
GMAIL_ONLY_UNSEEN=false
GMAIL_MARK_AS_READ=false
DATA_DIR=data
SQLITE_ENABLED=true
SQLITE_DB_PATH=data/tgos_results.db
ACCESS_ENABLED=true
ACCESS_DB_PATH=data/tgos_results.accdb
HTTP_TIMEOUT_SECONDS=30
HTTP_MAX_RETRIES=3
WATCH_INTERVAL_SECONDS=300
LOG_LEVEL=INFO
```

#### 常見設定範例 B：使用本機 Classic Outlook
```dotenv
MAIL_SOURCE=outlook
# OUTLOOK_ACCOUNT 留空代表使用預設信箱；可透過 GUI「偵測本機 Outlook 信箱」自動帶入
OUTLOOK_ACCOUNT=
OUTLOOK_FOLDER=INBOX
GMAIL_SEARCH_FROM=tgos99@gmail.com
GMAIL_SUBJECT_KEYWORD=全國門牌地址定位服務-批次地址定位服務結果通知信
GMAIL_LOOKBACK_DAYS=14
GMAIL_ONLY_UNSEEN=false
GMAIL_MARK_AS_READ=false
DATA_DIR=data
SQLITE_ENABLED=true
SQLITE_DB_PATH=data/tgos_results.db
ACCESS_ENABLED=true
ACCESS_DB_PATH=data/tgos_results.accdb
HTTP_TIMEOUT_SECONDS=30
HTTP_MAX_RETRIES=3
WATCH_INTERVAL_SECONDS=300
LOG_LEVEL=INFO
```

#### 全部 22 項環境參數完整說明

| 分組 | 參數名稱 | 預設值 | 說明 |
| --- | --- | --- | --- |
| **收信來源與認證** | `MAIL_SOURCE` | `gmail` | 收信來源：`gmail`（IMAP）或 `outlook`（本機 Classic Outlook） |
| | `OUTLOOK_ACCOUNT` | `（空）` | Classic Outlook 指定帳號或顯示名稱（留空使用預設信箱） |
| | `OUTLOOK_FOLDER` | `INBOX` | Classic Outlook 資料夾（支援 `INBOX` 或 `收件匣/TGOS` 等子路徑） |
| | `GMAIL_IMAP_HOST` | `imap.gmail.com` | Gmail IMAP 伺服器位址 |
| | `GMAIL_IMAP_PORT` | `993` | IMAP SSL 連接埠 |
| | `GMAIL_EMAIL` | `your_account@gmail.com` | 接收 TGOS 通知信的 Gmail 帳號 |
| | `GMAIL_APP_PASSWORD` | `xxxx xxxx xxxx xxxx` | Google 兩步驟驗證產生的 16 碼應用程式密碼（空白會自動忽略） |
| | `GMAIL_MAILBOX` | `INBOX` | 搜尋的 Gmail 信箱資料夾（僅 Gmail 使用） |
| **通知信搜尋條件** | `GMAIL_SEARCH_FROM` | `tgos99@gmail.com` | 寄件者過濾條件（Gmail / Outlook 共用） |
| | `GMAIL_SUBJECT_KEYWORD` | `全國門牌地址定位服務-批次地址定位服務結果通知信` | 主旨關鍵字過濾條件（Gmail / Outlook 共用） |
| | `GMAIL_LOOKBACK_DAYS` | `14` | 搜尋最近幾天的信件（Gmail / Outlook 共用） |
| | `GMAIL_ONLY_UNSEEN` | `false` | 是否僅搜尋未讀信件（`true` / `false`，共用） |
| | `GMAIL_MARK_AS_READ` | `false` | 成功處理後是否標記為已讀（`true` / `false`，共用） |
| **輸出與資料庫** | `DATA_DIR` | `data` | 資料輸出根目錄（相對路徑以 `backend/` 或 `.exe` 所在目錄為基準） |
| | `SQLITE_ENABLED` | `true` | 是否寫入 SQLite 資料庫 |
| | `SQLITE_DB_PATH` | `data/tgos_results.db` | SQLite 資料庫檔案路徑 |
| | `ACCESS_ENABLED` | `true` | 是否同步寫入 Microsoft Access 資料庫 |
| | `ACCESS_DB_PATH` | `data/tgos_results.accdb` | Microsoft Access 資料庫檔案路徑 |
| **下載與執行** | `HTTP_TIMEOUT_SECONDS` | `30` | 下載成果 CSV 的 HTTP 逾時秒數 |
| | `HTTP_MAX_RETRIES` | `3` | 下載失敗時的最大重試次數 |
| | `WATCH_INTERVAL_SECONDS` | `300` | `--watch` 定時輪詢間隔秒數 |
| | `LOG_LEVEL` | `INFO` | 日誌記錄等級（例如 `INFO`、`DEBUG`） |

---

## 步驟 4：準備第一份門牌輸入 CSV 檔案

由於 `.gitignore` 已排除所有 `*.csv`，初次使用須自行建立或準備門牌輸入檔：

- **必要欄位**：標題列須包含 `id` 與 `Address`（可附帶空的 `Response_Address,Response_X,Response_Y` 欄位）。
- **支援編碼**：`utf-8-sig`、`utf-8`、`cp950`、`big5`（建議存為 **UTF-8**）。
- **筆數限制**：TGOS 每日上限為 `10,000` 筆，超過時前端介面會顯示橘色警告。
- **快捷預選**：若將檔案命名為 `Address_100.csv` 並放在前端程式同層目錄，開啟前端 GUI 時會自動預選。

範例內容：
```csv
id,Address,Response_Address,Response_X,Response_Y
1,新北市中和區平河里1鄰連城路260號1樓,,,
2,新北市三峽區龍埔里5鄰三樹路336號1樓,,,
3,新北市新莊區中信里13鄰中和街204巷1號,,,
```

---

## 步驟 5：首次環境驗證與試跑流程

完成安裝與設定後，建議依序執行以下檢查，確認全線環境正常：

### 5.1 執行後端單元測試（原始碼模式）
```powershell
cd backend
pytest -v
```
確認所有單元測試皆為 `PASSED`。

### 5.2 檢查 Access ODBC 驅動（有啟用 Access 時）
```powershell
python -c "import pyodbc; print([d for d in pyodbc.drivers() if 'Access' in d])"
```
預期輸出應包含 `Microsoft Access Driver (*.mdb, *.accdb)`。若輸出為空串列 `[]`，請補安裝 64-bit Microsoft Access Database Engine，或於 `.env` 設定 `ACCESS_ENABLED=false`。

### 5.3 測試前端自動填表環境（測試模式，不實際送出）
- **GUI 操作**：
  1. 雙擊 `frontend\start_ui.bat`（或 `TGOS_Address_Uploader.exe`）。
  2. 確認「1. APIKEY 設定」顯示綠字就緒，並在「2. 選擇門牌 CSV 檔案」選取測試 CSV。
  3. 勾選「**測試模式（僅自動填表與截圖，不按下「進行批次比對」送出）**」。
  4. 點擊「**1. 開啟瀏覽器並登入**」，於彈出的 Chrome / Edge 完成 TGOS / Google 登入後**保持視窗開啟**。
  5. 點擊「**2. 開始上傳並進行批次比對**」，確認能自動填入 APIKEY、選取 `EPSG:4326`、掛載 CSV，並於 `screenshots\` 產生 `tgos_pre_submit_*.png`。
- **CLI 操作**：
  ```powershell
  cd frontend
  python tgos_uploader.py Address_100.csv --dry-run
  ```

### 5.4 測試後端收信與資料庫建立（預覽 → 首次同步）
1. **先執行預覽搜尋（不下載、不寫入）**：
   ```powershell
   cd backend
   python main.py --dry-run
   # 若使用本機 Outlook，可改為：
   # python main.py --dry-run --source outlook
   ```
   （也可在 GUI 點擊「**預覽搜尋 (`--dry-run`)**」），確認能成功連線信箱並列出 TGOS 通知信與連結。
2. **執行首次正式同步**：
   ```powershell
   python main.py --once
   ```
   （也可在 GUI 點擊「**執行一次同步 (`--once`)**」）。執行完成後，確認 `data/` 下已自動建立 `tgos_results.db` 與 `tgos_results.accdb`（若有啟用），並可於 GUI「**資料庫檢視**」分頁切換檢視內容。

---

## 步驟 6（選用）：重新打包免安裝執行檔

若在原始碼模式下修改過程式，需要重新產生 `.exe` 單一執行檔：

1. 先安裝 PyInstaller：
   ```powershell
   pip install pyinstaller
   ```
2. 分別執行對應目錄內的打包腳本：
   ```powershell
   # 產出 frontend\dist\TGOS_Address_Uploader.exe
   cd frontend && build_exe.bat

   # 產出 backend\dist\TGOS_Result_Extractor.exe
   cd ..\backend && build_exe.bat
   ```

---

## 常見建置與設定問題排除（FAQ）

| 問題現象 | 原因與排除方式 |
| --- | --- |
| 雙擊 `start_ui.bat` 提示 `Python not found` | 安裝 Python 時未勾選「Add python.exe to PATH」；請重新安裝或手動將 Python 與 `Scripts\` 路徑加入系統環境變數 `PATH`。 |
| 提示找不到 `Microsoft Access Driver (*.mdb, *.accdb)` | 本機未安裝 Access Database Engine，或安裝了與 Python 不同位元數的版本（例如 32-bit 驅動配 64-bit Python）。請改裝 **64-bit** 驅動，或在 `.env` 將 `ACCESS_ENABLED` 設為 `false`。 |
| Gmail 連線顯示驗證失敗 | 誤用一般 Google 帳號密碼。請確認已開啟「兩步驟驗證」、改用 16 碼「應用程式密碼」填入 `GMAIL_APP_PASSWORD`，並已啟用 Gmail IMAP。 |
| 本機 Outlook 連線失敗或找不到信件 | 1. 確認開啟的是傳統版 **Outlook (classic)**（非 New Outlook）。<br>2. 確認本工具與 Outlook 皆以一般使用者權限執行。<br>3. 於 GUI「環境設定」點擊「**偵測本機 Outlook 信箱**」確認 `OUTLOOK_ACCOUNT` 與 `OUTLOOK_FOLDER` 設定正確。 |
| 前端點擊開啟瀏覽器時 CDP `9333` 連線失敗 | 請先關閉先前異常殘留的 `chrome.exe` / `msedge.exe` 背景程序或確認無其他程式佔用 `9333` 埠後重試。 |
