# TGOS 批次門牌地址定位自動化教學影片（video）

本目錄使用 **Remotion 4 + TypeScript** 搭配 Python **`edge-tts`**（`zh-TW-HsiaoChenNeural`）合成國語旁白與影格級同步字幕，產出 **1080p 完整單支教學影片**（`TgosTutorial`，約 `09:05`）與 **1280×720 YouTube 上傳縮圖**（`YoutubeThumbnail`）。

---

## 環境需求

- **Node.js**：建議 v20 以上（已驗證 v24）
- **Python**：3.10 以上，並安裝 `edge-tts`（`pip install edge-tts`）
- **FFmpeg / FFprobe**：須已安裝並加入系統 `PATH`（供語音合併、時長量測與影音編碼）
- **瀏覽器**：本機已安裝 Google Chrome 或 Microsoft Edge（供 Remotion 無頭算圖使用）
- **Windows 字型**：系統已安裝 `Noto Sans TC`、`Microsoft JhengHei UI`、`Consolas`

---

## 目錄結構

```text
video/
├── .gitignore                        # 忽略 node_modules/、.remotion/、out/、public/audio/
├── package.json                      # Remotion 與 npm scripts 設定
├── remotion.config.ts                # JPEG 算圖與覆寫設定
├── tsconfig.json                     # TypeScript 編譯設定
├── CHAPTERS.txt                      # 對應影片的 MM:SS 章節時間軸
├── scripts/
│   └── generate_audio.py             # edge-tts 語音合成、ffmpeg 合併與 timeline.ts 產生器
├── public/
│   ├── assets/                       # 前後端應用程式圖示 (frontend_icon.png / backend_icon.png)
│   └── audio/                        # 產生的 11 段 44.1kHz 立體聲 MP3（不入版控）
├── out/                              # 算圖產出的 MP4 與縮圖 PNG（不入版控）
└── src/
    ├── index.ts                      # Remotion 進入點 (registerRoot)
    ├── Root.tsx                      # 註冊 TgosTutorial 與 YoutubeThumbnail
    ├── TgosTutorial.tsx              # 串接 11 個場景與對應音軌
    ├── theme.ts                      # 色彩系統、字型常數與 6 章節標題
    ├── generated/
    │   └── timeline.ts               # 由 generate_audio.py 自動產生之影格與字幕時間軸
    ├── components/                   # 共用 UI 與動畫元件
    │   ├── StudioFrame.tsx           # 1920×1080 攝影棚外框、頂部章節進度列與底部字幕條
    │   ├── AppWindow.tsx             # Windows 11 / Tkinter 桌面視窗與 LabelFrame 模擬器
    │   ├── AnimatedCursor.tsx        # 路徑補間滑鼠游標與點擊波紋動畫
    │   └── CalloutBadge.tsx          # 提示與警告字卡 (CalloutBanner)
    └── scenes/                       # 11 個教學場景與 YouTube 縮圖組件
        ├── Scene01Intro.tsx
        ├── Scene02Overview.tsx
        ├── Scene03PrepEnv.tsx
        ├── Scene04PrepMail.tsx
        ├── Scene05FrontendCfg.tsx
        ├── Scene06FrontendDryRun.tsx
        ├── Scene07FrontendSubmit.tsx
        ├── Scene08BackendEnv.tsx
        ├── Scene09BackendSync.tsx
        ├── Scene10BackendDb.tsx
        ├── Scene11FaqOutro.tsx
        └── YoutubeThumbnail.tsx
```

---

## 安裝與常用指令

```powershell
cd video

# 1. 安裝 Node.js 與 Python 相依套件
npm install
pip install edge-tts

# 2. 產生 11 段國語旁白 MP3、src/generated/timeline.ts 與 CHAPTERS.txt
npm run audio

# 3. 開啟 Remotion Studio 互動預覽影片與縮圖
npm run dev

# 4. 執行 TypeScript 型別檢查
npm run typecheck

# 5. 輸出 1080p 完整教學影片 -> out/TGOS_完整操作教學.mp4
npm run render

# 若需明確指定本機 Chrome 執行檔路徑：
npx remotion render src/index.ts TgosTutorial out/TGOS_完整操作教學.mp4 --codec=h264 --image-format=jpeg --jpeg-quality=90 --browser-executable="C:\Program Files\Google\Chrome\Application\chrome.exe"

# 6. 輸出 YouTube 縮圖 (1280×720) -> out/TGOS_YouTube_Thumbnail.png
npm run thumbnail
```

---

## 場景與章節一覽表

| 時間碼 | 章節 | 場景元件 | 內容摘要 |
| --- | --- | --- | --- |
| `00:00` | 1. 流程總覽 | `Scene01Intro.tsx` | 工具簡介、傳統人工流程與自動化痛點對比 |
| `00:44` | 1. 流程總覽 | `Scene02Overview.tsx` | 整體作業流程圖與前後端雙 `.exe` 介紹 |
| `01:28` | 2. 事前準備 | `Scene03PrepEnv.tsx` | Windows / 瀏覽器 / APIKEY 與門牌 CSV 格式規範 |
| `02:10` | 2. 事前準備 | `Scene04PrepMail.tsx` | Gmail (IMAP 應用程式密碼) vs. Classic Outlook 與 Access 驅動 |
| `03:01` | 3. 前端上傳 | `Scene05FrontendCfg.tsx` | 前端 `.env` APIKEY 設定、金鑰遮罩與 CSV 即時驗證 |
| `03:48` | 3. 前端上傳 | `Scene06FrontendDryRun.tsx` | 測試模式 (`--dry-run`)、CDP `9333` 開啟瀏覽器登入與不關窗提醒 |
| `04:39` | 3. 前端上傳 | `Scene07FrontendSubmit.tsx` | 正式批次送出、自動彈窗處理與雙截圖 (`screenshots/`) 核對 |
| `05:21` | 4. 後端解析 | `Scene08BackendEnv.tsx` | 後端分頁四「環境設定 (`.env`)」與偵測本機 Outlook 信箱 |
| `06:12` | 4. 後端解析 | `Scene09BackendSync.tsx` | 分頁一「信件同步與輪詢」：`--dry-run`、`--once` 與 `--watch` |
| `07:05` | 4. 後端解析 | `Scene10BackendDb.tsx` | 分頁三「資料庫檢視」（雙擊檢視多筆候選座標）與 `data/` 產出總覽 |
| `07:57` | 5. 救援排錯與結語 | `Scene11FaqOutro.tsx` | 分頁二過期救援與補同步、四大 FAQ（`state.json` / `--force`）與專案文件 |

---

## 修改旁白與重新輸出流程

1. 編輯 `scripts/generate_audio.py` 中對應場景的 `lines` 文字。
2. 若該句先前已合成過暫存檔，請先刪除 `public/audio/tmp/`（或對應 `scene_XX_*.mp3`）。
3. 重新產生音訊與同步時間軸：
   ```powershell
   npm run audio
   ```
4. 確認無誤後依序執行型別檢查與重新算圖：
   ```powershell
   npm run typecheck
   npm run render
   ```

---

## 輸出規格與版控說明

| Composition ID | 輸出路徑 | 規格 |
| --- | --- | --- |
| `TgosTutorial` | `out/TGOS_完整操作教學.mp4` | `1920×1080` / `30 fps` / `H.264` + `AAC`（48 kHz 雙聲道）/ 約 `09:05` |
| `YoutubeThumbnail` | `out/TGOS_YouTube_Thumbnail.png` | `1280×720` / PNG（約 687 KB，符合 YouTube 2 MB 上限） |

- `out/`、`public/audio/`、`node_modules/` 與 `.remotion/` 皆已列入 `.gitignore` 排除，避免大型影音與相依套件進入 Git 版本庫；需要時可透過 `npm run audio`、`npm run render` 與 `npm run thumbnail` 隨時重建。
