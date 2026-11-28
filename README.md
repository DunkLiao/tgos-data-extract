# TGOS 批次門牌地址定位自動化工具組

本專案提供一套完整的 Windows 桌面與命令列自動化工具，協助使用者自動化處理內政部 **TGOS 全國門牌地址定位服務** 的批次比對流程，分為兩大獨立模組：

1. **前端上傳工具（`frontend` / `TGOS_Address_Uploader.exe`）**
   透過本機正常 Chrome / Edge 瀏覽器（CDP 除錯埠 `9333`）輔助完成 TGOS 會員 / Google 登入後，自動填入 `TGOS_APIKEY`、選取 `EPSG:4326` (WGS84) 坐標系統、掛載門牌 CSV、自動處理確認與結果彈窗，並留存操作前後截圖。
2. **後端擷取與解析工具（`backend` / `TGOS_Result_Extractor.exe`）**
   支援 **Gmail IMAP** 與 **本機傳統版桌面 Outlook（Classic Outlook / COM）** 雙來源切換，自動搜尋 TGOS 結果通知信、擷取內文下載連結、下載成果 CSV 並另存新檔、解析比對狀態（單筆成功／多筆候選／查無門牌）、匯出標準化 CSV / JSON / 統計摘要，並同步寫入 **SQLite**（`tgos_results.db`）與 **Microsoft Access**（`tgos_results.accdb`），同時內建資料庫檢視器與離線本機解析功能。

---

## 目錄

- [整體作業流程圖](#整體作業流程圖)
- [專案目錄結構](#專案目錄結構)
- [事前準備與環境需求](#事前準備與環境需求)
- [安裝與啟動方式](#安裝與啟動方式)
- [前端操作指南：批次門牌地址自動上傳](#前端操作指南批次門牌地址自動上傳)
- [後端操作指南：回覆信件自動擷取與解析](#後端操作指南回覆信件自動擷取與解析)
- [輸出檔案與資料庫結構說明](#輸出檔案與資料庫結構說明)
- [常見問題排除 (FAQ)](#常見問題排除-faq)
- [開發與單元測試](#開發與單元測試)

---

## 整體作業流程圖

```mermaid
flowchart TD
    A["準備門牌 CSV 檔案\n(必要欄位: id, Address)"] --> B["前端工具\nTGOS_Address_Uploader"]
    B --> C["開啟正常 Chrome / Edge (CDP 9333)\n完成 Google / TGOS 會員登入"]
    C --> D["自動填入 APIKEY 與 EPSG:4326\n掛載 CSV 並送出批次比對"]
    D --> E["TGOS 伺服器進行批次比對\n完成後寄發通知信至信箱\n(Gmail / 本機 Outlook)"]
    E --> F["後端工具\nTGOS_Result_Extractor"]
    F --> G["透過 Gmail IMAP 或本機 Outlook 搜尋通知信\n並擷取 CSV 下載連結"]
    G --> H["下載成果 CSV 並解析比對狀態\n(matched / multiple / not_found)"]
    H --> I["匯出標準化檔案\n*_parsed.csv / *_parsed.json / *_summary.json"]
    H --> J["寫入資料庫\nSQLite (.db) 與 Access (.accdb)"]

    K["已有本機 TGOS 成果 CSV"] -.->|"離線解析 (--parse-file)"| H
    J -.->|"補同步 (--sync-to-access)"| L["Microsoft Access (.accdb)"]
```

---

## 專案目錄結構

```text
tgos-data-extract/
├── .gitignore                         # 忽略 .env、*.csv、data/、dist/、*.db 等
├── README.md                          # 本操作手冊
├── docs/                              # 操作手冊簡報與 PDF
│   ├── TGOS_使用者操作手冊.pptx
│   └── TGOS_使用者操作手冊.pdf
├── frontend/                          # 前端：TGOS 自動上傳工具
│   ├── app.py                         # TTK 圖形介面主程式
│   ├── tgos_uploader.py               # Playwright CDP 自動化上傳核心與 CLI
│   ├── start_ui.bat                   # 快速啟動圖形介面（Windows）
│   ├── build_exe.bat                  # PyInstaller 打包執行檔腳本
│   ├── TGOS_Address_Uploader.spec     # PyInstaller 設定檔
│   ├── requirements.txt               # 前端 Python 相依套件
│   ├── .env.example                   # APIKEY 設定範例檔
│   ├── assets/                        # 應用程式圖示
│   ├── screenshots/                   # 自動儲存的填表與送出結果截圖
│   └── dist/
│       └── TGOS_Address_Uploader.exe  # 免安裝執行檔
│
└── backend/                           # 後端：回覆信件自動擷取與解析工具
    ├── app.py                         # TTK 圖形介面主程式（含 4 大功能分頁）
    ├── main.py                        # 命令列 (CLI) 入口
    ├── README.md                      # 後端模組簡要說明
    ├── start_ui.bat                   # 快速啟動圖形介面（Windows）
    ├── build_exe.bat                  # PyInstaller 打包執行檔腳本
    ├── TGOS_Result_Extractor.spec     # PyInstaller 設定檔
    ├── requirements.txt               # 後端 Python 相依套件
    ├── .env.example                   # 收信來源 (Gmail/Outlook) / 輸出 / 資料庫設定範例檔
    ├── assets/                        # 應用程式圖示
    ├── src/                           # 核心模組
    │   ├── config.py                  # 環境變數讀取與 .env 寫入
    │   ├── gmail_client.py            # Gmail IMAP 搜尋與信件讀取
    │   ├── outlook_client.py          # 本機 Classic Outlook (COM/MAPI) 搜尋與讀取
    │   ├── link_extractor.py          # 信件內文連結與到期日擷取
    │   ├── file_downloader.py         # 成果 CSV 下載與內容驗證
    │   ├── tgos_parser.py             # 成果 CSV 解析（單筆/多筆/找不到）
    │   ├── exporter.py                # 匯出 parsed CSV / JSON / summary JSON
    │   ├── sqlite_store.py            # SQLite 資料庫讀寫
    │   ├── access_store.py            # Microsoft Access (.accdb) 讀寫
    │   ├── state_store.py             # 已處理信件與任務狀態紀錄 (state.json)
    │   └── pipeline.py                # 同步、本機解析與 DB 同步流程串接
    ├── tests/
    │   └── test_backend.py            # 後端單元測試
    ├── data/                          # 執行時自動建立的資料輸出目錄
    │   ├── emails/                    # 原始信件 (.eml / .msg) 與 .metadata.json
    │   ├── downloads/                 # 下載之原始成果 CSV
    │   ├── parsed/                    # 解析後之 CSV / JSON / 摘要 JSON
    │   ├── logs/backend.log           # 執行紀錄檔
    │   ├── state.json                 # 已處理防重複紀錄
    │   ├── tgos_results.db            # SQLite 資料庫
    │   └── tgos_results.accdb         # Microsoft Access 資料庫
    └── dist/
        └── TGOS_Result_Extractor.exe  # 免安裝執行檔
```

> **註**：門牌輸入與成果 `.csv` 檔皆已由 `.gitignore` 排除，不隨專案入庫，請依下方格式規範自行準備。

---

## 事前準備與環境需求

### 1. 系統與瀏覽器需求
- **作業系統**：Windows 10 / Windows 11。
- **瀏覽器（前端必備）**：本機須已安裝 **Google Chrome** 或 **Microsoft Edge**（工具會依序自動搜尋系統安裝路徑）。
- **Python 環境（僅從原始碼執行時需要）**：建議 Python 3.10 以上。

### 2. TGOS APIKEY 申請
- 須具備 TGOS 會員帳號，並向 TGOS 申請審核通過之「批次門牌地址比對 APIKEY」。

### 3. 收信來源設定（Gmail IMAP 或本機 Classic Outlook）
- **Gmail（IMAP）**：由於 Google 不允許直接使用一般帳號密碼透過 IMAP 登入，請先開啟「兩步驟驗證」並建立 16 碼「應用程式密碼」填入後端 `.env`，並確認 Gmail 已啟用 IMAP。
- **本機 Outlook（Classic）**：需使用傳統版 **Outlook (classic)**（新版 New Outlook for Windows 不支援 COM 自動化）。不需輸入帳號密碼，直接讀取本機已登入之 Outlook 信箱；請確認本工具與 Outlook 使用相同權限層級執行（勿一邊以系統管理員身分執行）。支援將處理後的信件備份為原生 `.msg` 檔。

### 4. Microsoft Access 環境需求（選用）
- 若需同步寫入 `.accdb` 檔案，電腦須安裝與執行環境相同位元數（通常為 **64-bit**）的 **Microsoft Access Database Engine（`Microsoft Access Driver (*.mdb, *.accdb)`）**，且 Python 套件須包含 `pyodbc` 與 `pywin32`。
- 若環境未安裝 Access 驅動或僅需使用 SQLite，可於後端 `.env` 或 GUI 中將 `ACCESS_ENABLED` 設為 `false`。

---

## 安裝與啟動方式

### 方式 A：使用免安裝執行檔（推薦一般使用者）

兩個工具皆已打包為單一獨立執行檔，可直接複製至任意資料夾執行，設定檔與輸出資料夾會自動建立於執行檔同層目錄：

- **前端上傳工具**：雙擊執行 `frontend\dist\TGOS_Address_Uploader.exe`
  - 執行時會於同層目錄讀取或建立 `.env`、`.chrome_profile\` 與 `screenshots\`。
- **後端擷取工具**：雙擊執行 `backend\dist\TGOS_Result_Extractor.exe`
  - 執行時會於同層目錄讀取或建立 `.env` 與 `data\`。

### 方式 B：從 Python 原始碼執行

#### 前端設定與啟動
```powershell
cd frontend
pip install -r requirements.txt
copy .env.example .env
```
啟動圖形介面（任選一種方式）：
```powershell
start_ui.bat
# 或
python app.py
```

#### 後端設定與啟動
```powershell
cd backend
pip install -r requirements.txt
copy .env.example .env
```
啟動圖形介面（任選一種方式）：
```powershell
start_ui.bat
# 或
python app.py
# 或
python main.py --gui
```

#### 重新打包執行檔（選用）
若修改過原始碼，可分別執行對應資料夾內的 `build_exe.bat` 重新建置 `.exe`：
```powershell
# 前端打包 -> frontend\dist\TGOS_Address_Uploader.exe
cd frontend && build_exe.bat

# 後端打包 -> backend\dist\TGOS_Result_Extractor.exe
cd backend && build_exe.bat
```

---

## 前端操作指南：批次門牌地址自動上傳

### 前端自動化流程圖

```mermaid
flowchart TD
    S(["啟動 TGOS_Address_Uploader"]) --> A["讀取 .env 中的 TGOS_APIKEY"]
    A --> B["選擇並驗證門牌 CSV\n(檢查 id, Address 與編碼)"]
    B --> C["點擊「1. 開啟瀏覽器並登入」\n啟動一般 Chrome/Edge (CDP 9333)"]
    C --> D{"是否已登入\nTGOS 會員?"}
    D -->|"否"| E["自動開啟登入彈窗\n使用者手動完成 Google/會員登入"]
    E --> F["保持瀏覽器視窗開啟"]
    D -->|"是"| F
    F --> G["點擊「2. 開始上傳並進行批次比對」"]
    G --> H["自動填入 APIKEY、選取 EPSG:4326\n掛載 CSV 並儲存 pre_submit 截圖"]
    H --> I{"是否勾選\n測試模式?"}
    I -->|"是 (Dry Run)"| J["停止並維持原視窗開啟\n(不送出表單)"]
    I -->|"否 (正式上傳)"| K["點擊「進行批次比對」送出"]
    K --> L["偵測確認彈窗並自動點選「確定」\n等待 TGOS 回應結果彈窗"]
    L --> M["自動點擊結果彈窗「確定」\n儲存 result 截圖並記錄結果"]
```

### 1. 輸入門牌 CSV 格式規範
- **必要欄位**：標題列須包含 `id` 與 `Address`（可附帶空的 `Response_Address,Response_X,Response_Y` 欄位）。
- **支援編碼**：`utf-8-sig`、`utf-8`、`cp950`、`big5`（建議使用 UTF-8）。
- **每日筆數上限**：TGOS 每日上限為 `10,000` 筆，若超過該筆數，介面會顯示橘色提示警告。
- **檔案格式範例**（專案未隨附 CSV，請依下方格式自行建立；`*.csv` 已列入 `.gitignore`）：
  ```csv
  id,Address,Response_Address,Response_X,Response_Y
  1,新北市中和區平河里1鄰連城路260號1樓,,,
  2,新北市三峽區龍埔里5鄰三樹路336號1樓,,,
  3,新北市新莊區中信里13鄰中和街204巷1號,,,
  ```

### 2. 圖形介面操作步驟
1. **APIKEY 設定（區塊 1）**
   - 點擊「**開啟 `.env`**」，將 `TGOS_APIKEY=請填入你的APIKEY` 替換為真實的 TGOS APIKEY 並存檔。
   - 回到程式點擊「**重新讀取**」，狀態變為綠字即代表就緒。
2. **選擇門牌 CSV 檔案（區塊 2）**
   - 點擊「**選擇 CSV 檔案...**」選取自行準備的門牌 CSV 檔案（若同層自行放置 `Address_100.csv` 亦會自動預選）。
   - 系統會即時驗證欄位、編碼與資料筆數。
3. **確認上傳參數（區塊 3）**
   - 坐標系統固定為 `EPSG:4326 (WGS84)` 國際通用，其餘比對規則維持 TGOS 網頁預設值。
   - 若僅想測試自動填表與截圖而不實際送出，可勾選「**測試模式（僅自動填表與截圖，不按下「進行批次比對」送出）**」。
4. **開啟瀏覽器並登入**
   - 點擊「**1. 開啟瀏覽器並登入**」，工具會以正常 Chrome / Edge 開啟 TGOS 頁面（不帶自動化旗標，確保 Google 第三方登入正常運作）。
   - 於瀏覽器中完成 Google 或 TGOS 會員登入後，**請勿關閉瀏覽器視窗**。
5. **執行上傳**
   - 點擊「**2. 開始上傳並進行批次比對**」，工具會沿用同一個瀏覽器視窗完成填表、截圖與送出。
   - 執行完成後可點擊「**開啟截圖資料夾**」查看 `tgos_pre_submit_*.png` 與 `tgos_result_*.png`，或點擊「**關閉瀏覽器**」結束瀏覽器行程。

### 3. 前端命令列模式（CLI）
```powershell
cd frontend

# 請將 your_addresses.csv 替換為自行準備的門牌 CSV 路徑
# 測試模式（僅填表與截圖，不送出）
python tgos_uploader.py your_addresses.csv --dry-run

# 測試模式並允許使用佔位測試 APIKEY，執行後自動關閉瀏覽器
python tgos_uploader.py your_addresses.csv --dry-run --allow-placeholder-key --close-after

# 正式上傳
python tgos_uploader.py your_addresses.csv
```

---

## 後端操作指南：回覆信件自動擷取與解析

### 後端處理流程圖

```mermaid
flowchart TD
    S(["啟動 TGOS_Result_Extractor"]) --> A["讀取 .env 設定並驗證收信來源\n(Gmail / 本機 Classic Outlook)"]
    A --> B["連線 Gmail IMAP 或本機 Outlook (COM)\n依寄件者、主旨與回溯天數搜尋"]
    B --> C{"檢查 state.json\n此信件是否已處理?"}
    C -->|"是且未啟用 --force"| D["略過此信件"]
    C -->|"否或啟用 --force"| E["儲存原始信件 (.eml / .msg) 與 .metadata.json\n於 data/emails/"]
    E --> F["擷取 TGOS 下載連結與到期日"]
    F --> G{"HTTP 下載結果"}
    G -->|"404 或 410"| H["標記狀態為 expired\n寫入批次紀錄與 state.json"]
    G -->|"其他錯誤或內容非 CSV"| I["重試後仍失敗 -> 標記 failed"]
    G -->|"200 且 CSV 驗證通過"| J["儲存原始 CSV 於 data/downloads/"]
    J --> K["解析每筆門牌結果\n(matched / multiple / not_found)"]
    K --> L["匯出至 data/parsed/\n_parsed.csv / _parsed.json / _summary.json"]
    L --> M["寫入啟用之資料庫\nSQLite 與/或 Access"]
    M --> N["更新 state.json\n依設定決定是否標記信件已讀"]
```

### 1. 圖形介面四大分頁詳解

開啟 `TGOS_Result_Extractor.exe` 或執行 `python backend/app.py` 後，介面頂部會顯示目前的收信來源狀態（`Gmail 帳號` 或 `本機 Outlook 信箱／資料夾`）與 SQLite / Access 啟用狀態，下方分為四個操作分頁與即時執行日誌面板：

#### 分頁一：信件同步與輪詢
- **本次執行選項**（僅套用於當次操作，不會覆寫 `.env`）：
  - 可直接切換收信來源：`Gmail (IMAP)` / `本機 Outlook (Classic)`。
  - `強制重跑已處理項目 (--force)`、`僅搜尋未讀信件`、`處理後標記已讀`、`寫入 SQLite`、`寫入 Access (.accdb)`、調整`回溯天數`與`輪詢間隔(秒)`。
- **操作按鈕**：
  - **預覽搜尋 (`--dry-run`)**：僅搜尋信件與列出內文連結，不下載、不寫入檔案或資料庫。
  - **執行一次同步 (`--once`)**：執行一次完整的收信、下載、解析與寫入流程。
  - **開始定時輪詢 (`--watch`)** / **停止輪詢**：依設定的秒數間隔持續在背景定期檢查新信件。
  - **重新讀取 `.env`** / **開啟 data 資料夾**：快速重載設定或開啟輸出目錄。
- **最近一次同步結果**：即時顯示「找到信件」、「略過」、「連結數」、「成功」、「過期」、「失敗」六項統計數據。

#### 分頁二：本機 CSV 解析與資料庫同步
- **A. 本機成果檔解析 (`--parse-file`)**：
  - 不需設定收信來源即可點選「**選擇 CSV 檔案...**」直接解析本機已下載的 TGOS 成果檔（若同層自行放置 `Address_Finish.csv` 亦會自動預選）。
  - 點擊「**開始解析並匯出**」，會依據「信件同步與輪詢」分頁勾選的 SQLite / Access / 強制重跑設定寫入資料庫並匯出至 `data/parsed/`。
- **B. SQLite 同步至 Access (`--sync-to-access`)**：
  - 將現有 `tgos_results.db` 內所有批次補同步匯入 `tgos_results.accdb`（採用 Upsert 邏輯，可重複執行不會產生重複資料）。
  - 提供「**開啟 Access (`.accdb`)**」與「**開啟資料庫資料夾**」快捷按鈕。
  - *注意：同步或寫入時，請勿以獨佔模式開啟 `.accdb` 檔案，以免發生鎖定錯誤。*

#### 分頁三：資料庫檢視
- 可切換檢視 **SQLite** 或 **Access** 資料庫內容。
- 上方「**批次 (`email_runs`)**」清單顯示各次處理的狀態、信件 UID、總筆數、成功/多筆/找不到筆數、到期日、處理時間與 `job_id`。
- 點選任一批次後，下方「**地址明細 (`address_results`)**」會載入該批次所有地址，並支援依**狀態**（`全部` / `matched` / `multiple` / `not_found`）與**關鍵字**篩選。
- **雙擊任一明細列**，可開啟詳細視窗檢視該筆地址的所有候選地址與 X/Y 座標清單。

#### 分頁四：環境設定 (`.env`)
- 提供視覺化表單編輯全部 22 項環境參數，分為「**收信來源與搜尋條件**」與「**輸出與系統**」兩欄。
- 可於 `MAIL_SOURCE` 下拉切換 `gmail` / `outlook`，設定 `OUTLOOK_ACCOUNT` 與 `OUTLOOK_FOLDER`，並點擊「**偵測本機 Outlook 信箱**」自動帶入可用帳號。
- 可勾選「**顯示密碼**」檢視 Gmail 應用程式密碼，並支援「**儲存至 `.env`**」、「**從 `.env` 重新載入**」與「**以記事本開啟 `.env`**」。

---

### 2. `.env` 環境參數完整說明

| 參數名稱 | 預設值 | 說明 |
| --- | --- | --- |
| `MAIL_SOURCE` | `gmail` | 收信來源：`gmail`（IMAP）或 `outlook`（本機 Classic Outlook） |
| `OUTLOOK_ACCOUNT` | `（空）` | 本機 Outlook 指定信箱帳號或顯示名稱（留空使用預設信箱） |
| `OUTLOOK_FOLDER` | `INBOX` | 本機 Outlook 搜尋資料夾（支援 `INBOX`、`收件匣/TGOS` 等路徑） |
| `GMAIL_IMAP_HOST` | `imap.gmail.com` | Gmail IMAP 伺服器位址 |
| `GMAIL_IMAP_PORT` | `993` | IMAP SSL 連接埠 |
| `GMAIL_EMAIL` | `your_account@gmail.com` | 接收 TGOS 通知信的 Gmail 帳號 |
| `GMAIL_APP_PASSWORD` | `xxxx xxxx xxxx xxxx` | Google 兩步驟驗證產生的 16 碼應用程式密碼 |
| `GMAIL_MAILBOX` | `INBOX` | 搜尋的 Gmail 信箱資料夾名稱（僅 Gmail 使用） |
| `GMAIL_SEARCH_FROM` | `tgos99@gmail.com` | 過濾寄件者位址（Gmail / Outlook 共用） |
| `GMAIL_SUBJECT_KEYWORD` | `全國門牌地址定位服務-批次地址定位服務結果通知信` | 過濾信件主旨關鍵字（Gmail / Outlook 共用） |
| `GMAIL_LOOKBACK_DAYS` | `14` | 搜尋最近幾天的信件（Gmail / Outlook 共用） |
| `GMAIL_ONLY_UNSEEN` | `false` | 是否僅搜尋未讀信件 (`true`/`false`，Gmail / Outlook 共用） |
| `GMAIL_MARK_AS_READ` | `false` | 成功處理後是否自動標記為已讀 (`true`/`false`，Gmail / Outlook 共用） |
| `DATA_DIR` | `data` | 輸出資料根目錄（相對路徑以 `backend/` 為基準） |
| `SQLITE_ENABLED` | `true` | 是否寫入 SQLite 資料庫 |
| `SQLITE_DB_PATH` | `data/tgos_results.db` | SQLite 資料庫檔案路徑 |
| `ACCESS_ENABLED` | `true` | 是否同步寫入 Microsoft Access 資料庫 |
| `ACCESS_DB_PATH` | `data/tgos_results.accdb` | Access 資料庫檔案路徑 |
| `HTTP_TIMEOUT_SECONDS` | `30` | 下載 CSV 的 HTTP 逾時秒數 |
| `HTTP_MAX_RETRIES` | `3` | 下載失敗時的最大重試次數 |
| `WATCH_INTERVAL_SECONDS` | `300` | `--watch` 輪詢模式的間隔秒數 |
| `LOG_LEVEL` | `INFO` | 日誌記錄等級（如 `INFO`、`DEBUG`） |

---

### 3. 後端命令列模式（CLI）

```powershell
cd backend

# 開啟 TTK 圖形介面
python main.py --gui

# 預覽會處理的信件與連結（不下載、不寫入）
python main.py --dry-run

# 執行一次完整同步流程（依 .env 設定之來源）
python main.py --once

# 臨時指定使用本機 Classic Outlook 預覽或執行同步
python main.py --dry-run --source outlook
python main.py --once --source outlook

# 強制重新處理已處理過的信件與任務
python main.py --once --force

# 定時輪詢（可透過 --interval 指定秒數，預設讀取 .env）
python main.py --watch --interval 300

# 離線解析本機已下載的 TGOS 成果檔（不需收信設定，請替換為本機 TGOS 成果 CSV 路徑）
python main.py --parse-file path\to\your_tgos_result.csv

# 將 SQLite 內所有批次同步匯入 Access
python main.py --sync-to-access

# 指定自訂 .env 設定檔路徑
python main.py --once --env-file custom.env
```

---

## 輸出檔案與資料庫結構說明

### 1. 產出檔案總覽

| 模組 | 路徑 | 說明 |
| --- | --- | --- |
| 前端 | `screenshots/tgos_pre_submit_*.png` | 送出表單前的填表確認截圖 |
| 前端 | `screenshots/tgos_result_*.png` | 點擊送出並處理彈窗後的結果截圖 |
| 後端 | `data/emails/` | 備份的原始信件檔（Gmail 為 `.eml`，本機 Outlook 為 `.msg`）與 `.metadata.json` |
| 後端 | `data/downloads/` | 從通知信連結下載的原始成果 CSV（命名格式：`{時間}_{job_id}_{檔名}`） |
| 後端 | `data/parsed/*_parsed.csv` | 解析後的標準化 CSV（UTF-8 with BOM） |
| 後端 | `data/parsed/*_parsed.json` | 含批次中繼資料、統計摘要與完整候選清單的 JSON |
| 後端 | `data/parsed/*_summary.json` | 統計摘要及 `not_found` / `multiple` 異常明細清單 |
| 後端 | `data/tgos_results.db` | SQLite 關聯式資料庫 |
| 後端 | `data/tgos_results.accdb` | Microsoft Access 資料庫（自動建立） |
| 後端 | `data/state.json` | 已處理信件與任務狀態紀錄（防重複處理） |
| 後端 | `data/logs/backend.log` | 後端執行日誌檔 |

### 2. 比對狀態與解析欄位說明

- **三種比對狀態（`status`）**：
  - `matched`：單一候選結果。
  - `multiple`：多筆候選結果（TGOS 原始欄位以 `;` 分隔），`primary_*` 欄位預設取第 1 筆作為主座標，所有候選明細完整保留於 JSON 與 `address_candidates` 資料表。
  - `not_found`：找不到指定的門牌地址（`match_count = 0`）。
- **`*_parsed.csv` 輸出欄位（共 10 欄）**：
  `id`, `Address`, `Response_Address`, `Response_X`, `Response_Y`, `status`, `match_count`, `primary_address`, `primary_x`, `primary_y`

### 3. 資料庫結構（SQLite 與 Access 相同）

```mermaid
erDiagram
    email_runs ||--o{ address_results : "batch_id (一對多)"
    address_results ||--o{ address_candidates : "result_id (一對多)"

    email_runs {
        int id PK
        string batch_key UK
        string gmail_uid
        string message_id
        string job_id
        string status
        int total_count
        int matched_count
        int multiple_count
        int not_found_count
        string processed_at
    }

    address_results {
        int id PK
        int batch_id FK
        string row_id
        string input_address
        string status
        int match_count
        string primary_address
        float primary_x
        float primary_y
    }

    address_candidates {
        int id PK
        int result_id FK
        int candidate_index
        string address
        float x
        float y
    }
```

---

## 常見問題排除 (FAQ)

- **Q1：前端點擊「開啟瀏覽器並登入」時出現除錯埠 `9333` 連線失敗？**
  - 請確認本機沒有其他程式佔用 `9333` 埠，或關閉先前異常殘留的 `chrome.exe` / `msedge.exe` 背景程序後重試。
- **Q2：已經在瀏覽器完成 Google 登入，但前端仍提示尚未登入？**
  - 請確認瀏覽器分頁已跳轉回 `https://www.tgos.tw/TGOS/Addr/Compare` 且右上角已顯示會員狀態（未顯示「登入」按鈕與登入彈窗）。
- **Q3：後端執行時出現 Gmail 登入驗證失敗？**
  - 請勿使用一般 Google 帳號密碼；須先開啟「兩步驟驗證」並建立 16 碼「應用程式密碼」填入 `GMAIL_APP_PASSWORD`，同時確認 Gmail 已啟用 IMAP。
- **Q4：本機 Outlook 連線失敗、出現權限錯誤或找不到信件？**
  - 請確認安裝並開啟的是傳統版 **Outlook (classic)**，新版 New Outlook for Windows 不支援本機 COM 自動化。
  - 若出現權限層級不一致錯誤，請確認本工具與 Outlook 皆以相同一般使用者權限執行（勿一邊以「系統管理員身分」執行）。
  - 若信件不在預設帳號或不在收件匣，可於圖形介面「環境設定」點擊「**偵測本機 Outlook 信箱**」填入 `OUTLOOK_ACCOUNT`，並設定 `OUTLOOK_FOLDER`（例如 `收件匣/TGOS`）。
- **Q5：為什麼同步結果顯示連結「過期（`expired`）」？**
  - TGOS 批次比對成果下載連結通常僅保留一週（7 天），超過效期後伺服器會回傳 HTTP `404` 或 `410`，工具會自動將該任務標記為 `expired`。
- **Q6：寫入 Microsoft Access (`.accdb`) 失敗或提示被鎖定？**
  - 請關閉目前正在開啟 `tgos_results.accdb` 的 Microsoft Access 視窗（不可獨佔開啟）。
  - 若提示找不到 `Microsoft Access Driver (*.mdb, *.accdb)`，請安裝與 Python 相同位元數（64-bit）的 Microsoft Access Database Engine，或於 `.env` 設定 `ACCESS_ENABLED=false` 改用 SQLite。
- **Q7：如何重新處理已經處理過的信件或任務？**
  - 於圖形介面勾選「**強制重跑已處理項目 (`--force`)**」，或在命令列加上 `--force` 參數（例如 `python main.py --once --force`）。

---

## 開發與單元測試

後端模組附有單元測試，可於 `backend` 目錄下執行：

```powershell
cd backend
pytest -v
```
