# TGOS 資料庫重置與重跑注意事項

本文件說明當使用者手動刪除 **SQLite**（`tgos_results.db`）與 **Microsoft Access**（`tgos_results.accdb`）資料庫檔案後，重新執行整個 TGOS 批次門牌地址定位自動化專案的實際行為、自動重建機制、常見陷阱與標準操作流程（SOP）。

---

## 結論摘要

> **刪除 `tgos_results.db` 與 `tgos_results.accdb` 後重跑整個專案，會成功且不會閃退。**
> 系統會在執行寫入時自動重新建立這兩個資料庫檔案，以及 `email_runs`、`address_results`、`address_candidates` 三張資料表與對應索引。

不過，重跑時有一個**最常見的陷阱**：
- **若只刪除資料庫檔案，卻未刪除 `data/state.json`（或未啟用 `--force`）**：程式仍會把過去已處理過的信件與任務視為「已完成」而略過，導致重建出來的資料庫是**空的**（只有之後新上傳並產生的新通知信才會寫入）。

---

## 各模組相依性與自動重建機制

| 模組 / 元件 | 對資料庫的相依性與重建行為 | 來源程式 |
| --- | --- | --- |
| **前端上傳工具** (`frontend/`) | 完全不讀取或寫入 SQLite / Access，刪除資料庫對門牌 CSV 上傳流程沒有任何影響。 | `frontend/app.py`, `frontend/tgos_uploader.py` |
| **SQLite 儲存層** (`SqliteStore`) | 初始化時自動建立父目錄與 `.db` 檔案，並執行 `CREATE TABLE IF NOT EXISTS` 建立 `email_runs`、`address_results`、`address_candidates` 三張資料表與索引；每次連線皆啟用 `PRAGMA foreign_keys = ON` 與 `PRAGMA journal_mode = WAL`。 | `backend/src/sqlite_store.py` |
| **Access 儲存層** (`AccessStore`) | 初始化時會檢查 `pyodbc` 與 `Microsoft Access Driver (*.mdb, *.accdb)` 驅動；若 `.accdb` 不存在，會透過 `_create_empty_accdb()` 依序嘗試以 COM `ADOX.Catalog`（`Provider=Microsoft.ACE.OLEDB.12.0`）與 `DAO.DBEngine.120` 建立空白 `.accdb`，再由 `_init_schema()` 自動建立資料表與索引。 | `backend/src/access_store.py` |
| **雙寫入協調器** (`DbWriters`) | 同時管理 SQLite 與 Access 寫入；若 Access 初始化或寫入失敗，會記錄錯誤並於報告中顯示警告，**不會阻斷 SQLite 寫入**。 | `backend/src/pipeline.py` |
| **後端 GUI 介面** (`backend/app.py`) | 啟動與切換至「資料庫檢視」分頁時，若偵測到 `.db` 或 `.accdb` 尚不存在，會安全顯示「尚未建立」或「資料庫尚未建立」，不會發生錯誤或閃退。 | `backend/app.py` |

---

## 重跑時必看的五大注意事項

### 注意事項 1：`state.json` 防重複機制（最常見陷阱）

- 後端在執行信件同步（`run_mail_sync` / `_process_link`）時，判斷某封信件或某個下載任務是否已處理，依據的是 `data/state.json` 中的 `processed_messages` 與 `processed_jobs`（只要狀態為 `completed` 或 `expired` 即視為已處理），**並不會回頭檢查 SQLite 或 Access 資料庫內是否真的還有該筆資料**。
- 兩者的行為差異如下：
  1. **只刪資料庫，不刪 `state.json` 且不加 `--force`**：執行 `--once` 後會重建出**空的**資料庫檔案，所有舊通知信都會顯示 `[已處理]` 並被略過。這適合「單純想歸零資料庫、只收集未來新案件」的情境。
  2. **連同 `state.json` 刪除，或重跑時加上 `--force`**（GUI 於「信件同步與輪詢」分頁勾選「**強制重跑已處理項目 (`--force`)**」）：程式會忽略 `state.json` 的舊紀錄，重新抓取通知信並寫回新建的資料庫。
- **搜尋條件也會影響重抓範圍**：`.env` 中的 `GMAIL_LOOKBACK_DAYS`（預設 `14` 天）與 `GMAIL_ONLY_UNSEEN`（預設 `false`）會限制信箱搜尋範圍。若先前已將通知信標為已讀，或信件日期超過設定的回溯天數，請確認 `GMAIL_ONLY_UNSEEN=false` 並調大 `GMAIL_LOOKBACK_DAYS`，否則即使加上 `--force` 也不會掃描到那些舊信件。

### 注意事項 2：TGOS 下載連結 7 天效期限制與舊資料還原方式

- TGOS 批次比對結果的伺服器下載連結通常僅保留約一週（7 天）。
- 若要重灌超過效期的舊通知信，即使刪除 `state.json` 或加上 `--force`，TGOS 伺服器仍會回傳 HTTP `404` 或 `410`，程式會將該任務標記為 `expired` 並寫入空的批次狀態，無法從網路取回舊 CSV。
- **本機備份還原方案**：過去已經成功下載過的原始成果 CSV 仍會保留在 `data/downloads/` 目錄下。若要將這些舊資料重新匯入剛建好的資料庫，可改用**本機成果檔解析**：
  - CLI：`python main.py --parse-file data\downloads\<檔案名稱>.csv`
  - GUI：切換至「**本機 CSV 解析與資料庫同步**」分頁，選取對應 CSV 後點擊「**開始解析並匯出**」。
  - 本機解析會以 `local:{檔名主幹}:{sha256前12碼}` 作為 `batch_key` 執行 Upsert 寫入，可重複執行且不會產生重複資料。

### 注意事項 3：刪除前的檔案鎖定與殘留暫存檔清理

- **關閉 Microsoft Access**：刪除 `tgos_results.accdb` 前，請先關閉正在開啟該檔案的 Microsoft Access 視窗；若目錄下存在殘留的鎖定檔 `tgos_results.laccdb`，也請一併確認 Access 已完全關閉後刪除。執行同步或解析寫入期間，切勿以獨佔模式開啟 `.accdb`。
- **一併刪除 SQLite WAL 暫存檔**：因 `SqliteStore` 啟用了 `WAL`（Write-Ahead Logging）日誌模式，刪除 `tgos_results.db` 時，若同目錄下同時存在 `tgos_results.db-wal` 與 `tgos_results.db-shm`，請務必**一併刪除**，避免舊的 WAL 交易紀錄殘留影響重建後的新資料庫。

### 注意事項 4：原始碼模式與 `.exe` 打包版有兩組獨立的 `data/` 目錄

依據 `backend/src/config.py` 中的 `BACKEND_DIR` 判斷邏輯：
- **從 Python 原始碼執行**（`python app.py` / `python main.py`）：預設讀寫 `backend/.env` 與 `backend/data/`（內含 `tgos_results.db`、`tgos_results.accdb`、`state.json` 等）。
- **執行免安裝打包檔**（`TGOS_Result_Extractor.exe`）：預設讀寫執行檔同層目錄下的 `.env` 與 `data/`（例如 `backend/dist/data/`）。

兩組目錄的資料庫與 `state.json` 完全獨立、互不干擾。刪除與重跑時，請務必確認清理與執行的屬於同一組目錄，避免「刪了 `backend/data/` 卻開 `dist/` 裡的 `.exe`」而誤以為資料沒清乾淨。

### 注意事項 5：指令執行順序與 Access 環境前提

- **兩個資料庫都刪除後，不可先單獨執行 `--sync-to-access`**：`run_sync_sqlite_to_access()` 會先檢查 `tgos_results.sqlite_path` 是否存在；若 SQLite 尚未重建，會直接回報「`找不到 SQLite 資料庫`」。請先執行一次 `--once` 或 `--parse-file` 讓系統建立並寫入資料。
- **Access 自動重建環境需求**：建立空白 `.accdb` 與寫入資料需要與 Python（或 `.exe`）相同位元數（通常為 **64-bit**）的 **Microsoft Access Database Engine（`Microsoft Access Driver (*.mdb, *.accdb)`）**，以及 `pyodbc` 與 `pywin32` 套件。若換到未安裝 Access 驅動的電腦重跑，請於 `.env` 將 `ACCESS_ENABLED` 設為 `false`，改為僅使用 SQLite。

---

## 常見重置情境與標準操作流程（SOP）

### 情境快速對照表

| 使用情境 | 需要刪除的檔案 | 重跑方式（CLI / GUI） | 預期結果 |
| --- | --- | --- | --- |
| **A. 清空資料庫，只保留未來新案件** | `.db`、`db-wal`、`db-shm`、`.accdb`、`.laccdb` | 正常執行前端上傳後，跑 `python main.py --once` | 舊信件維持略過；僅新通知信會寫入全新資料庫。 |
| **B. 清空重建，並重抓效期內（7 天內）信件** | 同上（可選：一併刪除 `state.json`） | `python main.py --once --force`（若已刪 `state.json` 則跑 `--once`） | 自動重建資料庫，並重新下載、解析及寫入未過期的信件。 |
| **C. 清空重建，改用本機備份 CSV 還原舊資料** | `.db`、`db-wal`、`db-shm`、`.accdb`、`.laccdb` | 針對 `data/downloads/` 執行 `--parse-file` | 不依賴信箱與網路效期，直接從本機 CSV 重建資料庫內容。 |
| **D. 僅刪除 Access，SQLite 仍保留** | 僅 `.accdb`、`.laccdb` | `python main.py --sync-to-access`（或 GUI 點擊補同步） | 自動重建 `.accdb` 並將 SQLite 內所有批次完整同步過去。 |

### 操作指令範例（PowerShell）

以下範例皆以 `backend/` 目錄執行為例（若使用打包版，請將路徑改為執行檔所在的 `dist/` 目錄）：

#### 情境 A：清空資料庫，僅接收未來新案件
```powershell
cd backend
Remove-Item data\tgos_results.db*, data\tgos_results.accdb, data\tgos_results.laccdb -ErrorAction SilentlyContinue
python main.py --once
```

#### 情境 B：清空資料庫，並重抓信箱內尚未過期的通知信
```powershell
cd backend
Remove-Item data\tgos_results.db*, data\tgos_results.accdb, data\tgos_results.laccdb, data\state.json -ErrorAction SilentlyContinue
python main.py --once
# 若不想刪除 state.json，也可保留 state.json 並改執行：
# python main.py --once --force
```

#### 情境 C：清空資料庫後，批次匯入 `data/downloads/` 內既有的原始 CSV
```powershell
cd backend
Remove-Item data\tgos_results.db*, data\tgos_results.accdb, data\tgos_results.laccdb -ErrorAction SilentlyContinue
Get-ChildItem data\downloads\*.csv | ForEach-Object {
    python main.py --parse-file $_.FullName
}
```

#### 情境 D：只刪除 Access，從現有 SQLite 一鍵重建並補同步
```powershell
cd backend
Remove-Item data\tgos_results.accdb, data\tgos_results.laccdb -ErrorAction SilentlyContinue
python main.py --sync-to-access
```

---

## 重跑後的驗證檢查清單

1. **檔案已重建**：確認 `data/tgos_results.db` 與 `data/tgos_results.accdb` 已重新產生且檔案大小正常。
2. **資料一致性檢查**：開啟後端 GUI（`python app.py` 或 `TGOS_Result_Extractor.exe`），切換至「**資料庫檢視**」分頁，分別點選 `SQLite` 與 `Access` 並按「重新整理」，確認兩邊的**批次數量（`email_runs`）**與**地址明細筆數（`address_results`）**一致。
3. **執行日誌檢查**：檢視 `data/logs/backend.log` 或 GUI 下方「執行日誌」面板，確認沒有出現 `Access 初始化失敗`、`Access 寫入失敗` 或檔案鎖定相關警告。
