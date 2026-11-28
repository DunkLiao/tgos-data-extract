import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { AnimatedCursor } from "../components/AnimatedCursor";
import { AppWindow, LabelFrame } from "../components/AppWindow";
import { CalloutBanner } from "../components/CalloutBadge";
import { COLORS, FONT_MONO, FONT_SANS } from "../theme";

export const Scene08BackendEnv: React.FC<{ durationInFrames: number }> = ({ durationInFrames }) => {
  const frame = useCurrentFrame();
  const p = frame / durationInFrames;
  const f = (frac: number) => Math.round(durationInFrames * frac);

  const isOutlook = p >= 0.45;
  const detectedAccount = p >= 0.56 ? "demo_user@company.com" : "";
  const savedToast = p >= 0.85;

  const waypoints = [
    { frame: 0, x: 500, y: 200 },
    { frame: f(0.24), x: 365, y: 185, click: true }, // MAIL_SOURCE
    { frame: f(0.50), x: 585, y: 585, click: true }, // 偵測本機 Outlook 信箱
    { frame: f(0.82), x: 115, y: 585, click: true }, // 儲存至 .env
  ];

  const tabs = ["信件同步與輪詢", "本機 CSV 解析與資料庫同步", "資料庫檢視", "環境設定 (.env)"];

  return (
    <div style={{ flex: 1, display: "flex", gap: 24, padding: "10px 6px", fontFamily: FONT_SANS, position: "relative" }}>
      {/* Left: Backend Window (Tab 4 active) */}
      <div style={{ flex: 1.6, position: "relative" }}>
        <AppWindow title="TGOS 回覆信件自動擷取與解析工具" iconFile="assets/backend_icon.png">
          {/* Header */}
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
            <span style={{ fontSize: 19, fontWeight: 800, color: "#0F172A" }}>
              TGOS 回覆信件自動擷取與解析
            </span>
            <span style={{ fontSize: 13, color: COLORS.backendDark, fontWeight: 700 }}>
              收信來源：{isOutlook ? "Outlook (Classic)" : "Gmail (IMAP)"} ｜ SQLite ✓ ｜ Access ✓
            </span>
          </div>

          {/* Notebook Tabs */}
          <div style={{ display: "flex", gap: 4, borderBottom: "2px solid #CBD5E1", marginBottom: 12 }}>
            {tabs.map((t, idx) => {
              const active = idx === 3;
              return (
                <div
                  key={t}
                  style={{
                    padding: "7px 14px",
                    fontSize: 13.5,
                    fontWeight: active ? 700 : 500,
                    backgroundColor: active ? "#FFFFFF" : "#E2E8F0",
                    color: active ? COLORS.backendDark : "#475569",
                    borderTopLeftRadius: 6,
                    borderTopRightRadius: 6,
                    border: active ? "1px solid #CBD5E1" : "1px solid transparent",
                    borderBottom: active ? "2px solid #FFFFFF" : "none",
                    marginBottom: -2,
                  }}
                >
                  {t}
                </div>
              );
            })}
          </div>

          {/* Tab 4 Two Columns */}
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16, flex: 1 }}>
            <LabelFrame title=" 收信來源與搜尋條件 " highlight={p < 0.7} highlightColor={COLORS.backendPrimary}>
              <div style={{ display: "flex", flexDirection: "column", gap: 9, fontSize: 13.5 }}>
                {[
                  ["收信來源 (MAIL_SOURCE)", isOutlook ? "outlook ▼" : "gmail ▼"],
                  ["Outlook 信箱帳號", detectedAccount || "（留空使用預設信箱）"],
                  ["Outlook 資料夾", "INBOX（或 收件匣/TGOS）"],
                  ["Gmail 帳號", "demo_user@gmail.com"],
                  ["應用程式密碼", "****************"],
                  ["寄件者", "tgos99@gmail.com"],
                  ["回溯天數", "14"],
                ].map(([k, v]) => (
                  <div key={k} style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <span style={{ color: "#334155", fontWeight: 600 }}>{k}</span>
                    <span
                      style={{
                        width: 215,
                        backgroundColor: "#F8FAFC",
                        border: "1px solid #CBD5E1",
                        borderRadius: 4,
                        padding: "4px 8px",
                        fontFamily: FONT_MONO,
                        fontSize: 12.5,
                        color: "#0F172A",
                      }}
                    >
                      {v}
                    </span>
                  </div>
                ))}
                <div style={{ fontSize: 13, color: "#475569", marginTop: 2 }}>
                  ☐ 顯示密碼（錄影與共用電腦請保持不勾選）
                </div>
              </div>
            </LabelFrame>

            <LabelFrame title=" 輸出與系統 " highlight={p >= 0.7 && p < 0.86} highlightColor={COLORS.backendPrimary}>
              <div style={{ display: "flex", flexDirection: "column", gap: 10, fontSize: 13.5 }}>
                {[
                  ["資料輸出目錄", "data"],
                  ["寫入 SQLite", "☑ true"],
                  ["SQLite 路徑", "data/tgos_results.db"],
                  ["寫入 Access", "☑ true"],
                  ["Access 路徑", "data/tgos_results.accdb"],
                  ["下載逾時 / 重試", "30 秒 / 3 次"],
                  ["輪詢間隔(秒)", "300"],
                ].map(([k, v]) => (
                  <div key={k} style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <span style={{ color: "#334155", fontWeight: 600 }}>{k}</span>
                    <span
                      style={{
                        width: 195,
                        backgroundColor: "#F8FAFC",
                        border: "1px solid #CBD5E1",
                        borderRadius: 4,
                        padding: "4px 8px",
                        fontFamily: FONT_MONO,
                        fontSize: 12.5,
                        color: "#0F172A",
                      }}
                    >
                      {v}
                    </span>
                  </div>
                ))}
              </div>
            </LabelFrame>
          </div>

          {/* Bottom Action Buttons */}
          <div style={{ display: "flex", gap: 10, marginTop: 12 }}>
            <div
              style={{
                backgroundColor: savedToast ? COLORS.backendPrimary : "#E2E8F0",
                color: savedToast ? "#FFFFFF" : "#0F172A",
                border: "1px solid #94A3B8",
                borderRadius: 6,
                padding: "7px 14px",
                fontSize: 13.5,
                fontWeight: 700,
              }}
            >
              儲存至 .env
            </div>
            <div style={{ backgroundColor: "#E2E8F0", border: "1px solid #94A3B8", borderRadius: 6, padding: "7px 14px", fontSize: 13.5 }}>
              從 .env 重新載入
            </div>
            <div style={{ backgroundColor: "#E2E8F0", border: "1px solid #94A3B8", borderRadius: 6, padding: "7px 14px", fontSize: 13.5 }}>
              以記事本開啟 .env
            </div>
            <div
              style={{
                backgroundColor: p >= 0.46 && p < 0.65 ? COLORS.backendPrimary : "#E2E8F0",
                color: p >= 0.46 && p < 0.65 ? "#FFFFFF" : "#0F172A",
                border: "1px solid #94A3B8",
                borderRadius: 6,
                padding: "7px 14px",
                fontSize: 13.5,
                fontWeight: 700,
              }}
            >
              偵測本機 Outlook 信箱
            </div>
          </div>

          {savedToast && (
            <div
              style={{
                position: "absolute",
                right: 28,
                bottom: 24,
                backgroundColor: "#065F46",
                color: "#ECFDF5",
                padding: "10px 18px",
                borderRadius: 8,
                fontSize: 15,
                fontWeight: 700,
                boxShadow: "0 8px 20px rgba(0,0,0,0.35)",
              }}
            >
              ✓ 已儲存設定至 .env
            </div>
          )}
        </AppWindow>
      </div>

      {/* Right: Summary Callouts */}
      <div style={{ flex: 0.65, display: "flex", flexDirection: "column", justifyContent: "center", gap: 18 }}>
        <CalloutBanner
          variant="success"
          enterFrame={f(0.12)}
          title="22 項參數視覺化表單"
          subtitle="不需手動編輯純文字 .env，所有收信與資料庫設定都能直接在介面完成。"
        />
        <CalloutBanner
          variant="info"
          enterFrame={f(0.48)}
          title="Outlook 一鍵偵測帳號"
          subtitle="選用 outlook 時，按「偵測本機 Outlook 信箱」即可自動帶入已登入信箱。"
        />
        <CalloutBanner
          variant="warning"
          enterFrame={f(0.75)}
          title="記得按「儲存至 .env」"
          subtitle="存檔後即永久生效，下次開啟軟體自動套用。"
        />
      </div>

      <AnimatedCursor waypoints={waypoints} />
    </div>
  );
};
