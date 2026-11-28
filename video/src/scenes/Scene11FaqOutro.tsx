import React from "react";
import { Img, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { AppWindow, LabelFrame } from "../components/AppWindow";
import { CalloutBanner } from "../components/CalloutBadge";
import { COLORS, FONT_MONO, FONT_SANS } from "../theme";

export const Scene11FaqOutro: React.FC<{ durationInFrames: number }> = ({ durationInFrames }) => {
  const frame = useCurrentFrame();
  const p = frame / durationInFrames;

  // Part A: 0 -> 0.36 (Tab 2 local parse & sync)
  // Part B: 0.36 -> 0.78 (4 FAQ cards)
  // Part C: 0.78 -> 1.0 (Outro + docs)

  if (p < 0.36) {
    return (
      <div style={{ flex: 1, display: "flex", gap: 24, padding: "10px 6px", fontFamily: FONT_SANS }}>
        <div style={{ flex: 1.55 }}>
          <AppWindow title="TGOS 回覆信件自動擷取與解析工具" iconFile="assets/backend_icon.png">
            <div style={{ display: "flex", gap: 4, borderBottom: "2px solid #CBD5E1", marginBottom: 14 }}>
              {["信件同步與輪詢", "本機 CSV 解析與資料庫同步", "資料庫檢視", "環境設定 (.env)"].map((t, idx) => (
                <div
                  key={t}
                  style={{
                    padding: "7px 14px",
                    fontSize: 13.5,
                    fontWeight: idx === 1 ? 700 : 500,
                    backgroundColor: idx === 1 ? "#FFFFFF" : "#E2E8F0",
                    color: idx === 1 ? COLORS.backendDark : "#475569",
                    borderTopLeftRadius: 6,
                    borderTopRightRadius: 6,
                    border: idx === 1 ? "1px solid #CBD5E1" : "1px solid transparent",
                    marginBottom: -2,
                  }}
                >
                  {t}
                </div>
              ))}
            </div>

            <LabelFrame
              title=" A. 本機成果檔解析 (--parse-file) "
              highlight={p < 0.20}
              highlightColor={COLORS.backendPrimary}
              style={{ marginBottom: 18 }}
            >
              <div style={{ display: "flex", gap: 10, marginBottom: 10 }}>
                <div style={{ flex: 1, backgroundColor: "#F8FAFC", border: "1px solid #CBD5E1", borderRadius: 6, padding: "7px 12px", fontFamily: FONT_MONO, fontSize: 13.5 }}>
                  data/downloads/20261128_job01_Address_Finish.csv
                </div>
                <div style={{ backgroundColor: "#E2E8F0", border: "1px solid #94A3B8", borderRadius: 6, padding: "7px 12px", fontSize: 13.5 }}>
                  選擇 CSV 檔案...
                </div>
              </div>
              <div style={{ display: "inline-block", backgroundColor: COLORS.backendPrimary, color: "#FFFFFF", borderRadius: 6, padding: "7px 14px", fontSize: 13.5, fontWeight: 700 }}>
                開始解析並匯出
              </div>
            </LabelFrame>

            <LabelFrame
              title=" B. SQLite 同步至 Access (--sync-to-access) "
              highlight={p >= 0.20}
              highlightColor={COLORS.amber}
              style={{ flex: 1 }}
            >
              <div style={{ fontSize: 14, color: "#334155", marginBottom: 12 }}>
                SQLite 來源：data/tgos_results.db → Access 目標：data/tgos_results.accdb
              </div>
              <div style={{ display: "flex", justifyContent: "space-between" }}>
                <div style={{ backgroundColor: COLORS.frontendPrimary, color: "#FFFFFF", borderRadius: 6, padding: "8px 16px", fontSize: 14, fontWeight: 700 }}>
                  將 SQLite 現有批次同步匯入 Access
                </div>
                <div style={{ display: "flex", gap: 8 }}>
                  <div style={{ backgroundColor: "#E2E8F0", border: "1px solid #94A3B8", borderRadius: 6, padding: "8px 12px", fontSize: 13.5 }}>
                    開啟 Access (.accdb)
                  </div>
                  <div style={{ backgroundColor: "#E2E8F0", border: "1px solid #94A3B8", borderRadius: 6, padding: "8px 12px", fontSize: 13.5 }}>
                    開啟資料庫資料夾
                  </div>
                </div>
              </div>
              <div style={{ marginTop: 14, fontSize: 14, fontWeight: 700, color: "#B45309" }}>
                ⚠ 可重複執行不重複寫入；同步前請先關閉 Microsoft Access 視窗避免檔案鎖定。
              </div>
            </LabelFrame>
          </AppWindow>
        </div>

        <div style={{ flex: 0.65, display: "flex", flexDirection: "column", justifyContent: "center", gap: 18 }}>
          <CalloutBanner
            variant="warning"
            enterFrame={6}
            title="連結 7 天過期救援"
            subtitle="TGOS 下載連結約保留一週，過期時可用 A 區從本機備份 CSV 直接解析入庫。"
          />
          <CalloutBanner
            variant="info"
            enterFrame={Math.round(durationInFrames * 0.18)}
            title="一鍵補齊 Access 資料庫"
            subtitle="若 .accdb 誤刪或先前關閉寫入，只要 SQLite 還在就能用 B 區一鍵重建補齊。"
          />
        </div>
      </div>
    );
  }

  if (p < 0.78) {
    const faqs = [
      {
        q: "1. 刪掉資料庫重跑卻是空的？",
        a: "因為 data/state.json 記錄了已處理信件！請勾選「強制重跑 (--force)」或連同 state.json 刪除（刪 .db 也要一併刪 .db-wal / .db-shm）。",
        color: COLORS.amber,
      },
      {
        q: "2. 找不到檔案或資料沒清空？",
        a: "免安裝 .exe 版與 Python 原始碼版會各自讀寫自己目錄下的 data/，清理與查詢時請確認屬於同一組目錄。",
        color: COLORS.frontendPrimary,
      },
      {
        q: "3. Gmail 或 Outlook 收信連不上？",
        a: "Gmail 須填 16 碼應用程式密碼並開啟 IMAP；Outlook 須為傳統版 Classic Outlook，且權限與工具一致。",
        color: COLORS.backendPrimary,
      },
      {
        q: "4. 前端報 CDP 9333 連線失敗？",
        a: "請確認無其他程式佔用 9333 埠，並關閉先前異常殘留的 chrome.exe 或 msedge.exe 背景程序後重試。",
        color: COLORS.red,
      },
    ];

    return (
      <div style={{ flex: 1, display: "flex", flexDirection: "column", padding: "12px 6px", fontFamily: FONT_SANS }}>
        <div style={{ fontSize: 28, fontWeight: 800, marginBottom: 20, color: COLORS.amber }}>
          實戰四大高頻踩雷與快速排錯
        </div>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 22, flex: 1 }}>
          {faqs.map((item) => (
            <div
              key={item.q}
              style={{
                backgroundColor: COLORS.bgCard,
                border: `2px solid ${item.color}77`,
                borderRadius: 16,
                padding: "24px 28px",
                display: "flex",
                flexDirection: "column",
                justifyContent: "center",
                gap: 12,
              }}
            >
              <div style={{ fontSize: 23, fontWeight: 800, color: item.color }}>{item.q}</div>
              <div style={{ fontSize: 19, color: "#E2E8F0", lineHeight: 1.55 }}>{item.a}</div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  // Part C: Outro + Docs
  const docs = [
    ["README.md", "完整功能介紹、流程圖、參數表與 FAQ"],
    ["docs/TGOS_使用者操作手冊.pdf", "圖文並茂的操作簡報手冊"],
    ["docs/TGOS_首次建置與環境設定指南.md", "Python 環境建置與 .env 22 項參數詳解"],
    ["docs/TGOS_資料庫重置與重跑注意事項.md", "資料庫清空、重建與本機還原 SOP"],
  ];

  return (
    <div style={{ flex: 1, display: "flex", flexDirection: "column", justifyContent: "space-between", padding: "14px 8px", fontFamily: FONT_SANS }}>
      <div
        style={{
          backgroundColor: COLORS.bgCard,
          border: `1px solid ${COLORS.borderSubtle}`,
          borderRadius: 18,
          padding: "26px 34px",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
        }}
      >
        <div>
          <div style={{ fontSize: 36, fontWeight: 800 }}>感謝收看！祝批次比對順利高效</div>
          <div style={{ fontSize: 19, color: COLORS.textMuted, marginTop: 8 }}>
            開發者／系統管理員如需 CLI 自動排程（--once / --watch）、pytest 測試或重新打包 .exe，請參閱專案文件
          </div>
        </div>
        <div style={{ display: "flex", gap: 16 }}>
          <Img src={staticFile("assets/frontend_icon.png")} style={{ width: 72, height: 72, objectFit: "contain" }} />
          <Img src={staticFile("assets/backend_icon.png")} style={{ width: 72, height: 72, objectFit: "contain" }} />
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20, flex: 1, marginTop: 22 }}>
        {docs.map(([file, desc]) => (
          <div
            key={file}
            style={{
              backgroundColor: COLORS.bgCard,
              border: `1.5px solid ${COLORS.frontendPrimary}55`,
              borderRadius: 14,
              padding: "20px 24px",
              display: "flex",
              flexDirection: "column",
              justifyContent: "center",
              gap: 8,
            }}
          >
            <div style={{ fontFamily: FONT_MONO, fontSize: 19, fontWeight: 700, color: "#38BDF8" }}>
              📄 {file}
            </div>
            <div style={{ fontSize: 18, color: "#E2E8F0" }}>{desc}</div>
          </div>
        ))}
      </div>
    </div>
  );
};
