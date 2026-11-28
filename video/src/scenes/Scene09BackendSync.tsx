import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { AnimatedCursor } from "../components/AnimatedCursor";
import { AppWindow, LabelFrame } from "../components/AppWindow";
import { CalloutBanner } from "../components/CalloutBadge";
import { COLORS, FONT_MONO, FONT_SANS } from "../theme";

export const Scene09BackendSync: React.FC<{ durationInFrames: number }> = ({ durationInFrames }) => {
  const frame = useCurrentFrame();
  const p = frame / durationInFrames;
  const f = (frac: number) => Math.round(durationInFrames * frac);

  const dryRan = p >= 0.24;
  const onceStarted = p >= 0.48;
  const onceDone = p >= 0.62;
  const watchHighlight = p >= 0.78;

  const waypoints = [
    { frame: 0, x: 500, y: 200 },
    { frame: f(0.22), x: 115, y: 278, click: true }, // 預覽搜尋 (--dry-run)
    { frame: f(0.46), x: 290, y: 278, click: true }, // 執行一次同步 (--once)
    { frame: f(0.78), x: 475, y: 278 },              // hover 開始定時輪詢 (--watch)
  ];

  const tabs = ["信件同步與輪詢", "本機 CSV 解析與資料庫同步", "資料庫檢視", "環境設定 (.env)"];

  const stats = onceDone
    ? [
        ["找到信件", "2"],
        ["略過", "0"],
        ["連結數", "2"],
        ["成功", "2"],
        ["過期", "0"],
        ["失敗", "0"],
      ]
    : [
        ["找到信件", "-"],
        ["略過", "-"],
        ["連結數", "-"],
        ["成功", "-"],
        ["過期", "-"],
        ["失敗", "-"],
      ];

  return (
    <div style={{ flex: 1, display: "flex", gap: 24, padding: "10px 6px", fontFamily: FONT_SANS, position: "relative" }}>
      <div style={{ flex: 1.65, position: "relative" }}>
        <AppWindow title="TGOS 回覆信件自動擷取與解析工具" iconFile="assets/backend_icon.png">
          {/* Header */}
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
            <span style={{ fontSize: 19, fontWeight: 800, color: "#0F172A" }}>
              TGOS 回覆信件自動擷取與解析
            </span>
            <span
              style={{
                fontSize: 13.5,
                color: COLORS.backendDark,
                fontWeight: 700,
                backgroundColor: "#DCFCE7",
                padding: "4px 10px",
                borderRadius: 6,
              }}
            >
              Outlook (Classic) ｜ SQLite ✓ ｜ Access ✓
            </span>
          </div>

          {/* Tabs */}
          <div style={{ display: "flex", gap: 4, borderBottom: "2px solid #CBD5E1", marginBottom: 10 }}>
            {tabs.map((t, idx) => {
              const active = idx === 0;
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

          {/* Options */}
          <LabelFrame title=" 本次執行選項（不會寫入 .env） " style={{ marginBottom: 10 }}>
            <div style={{ display: "flex", gap: 18, fontSize: 13.5, color: "#0F172A", marginBottom: 6 }}>
              <span>收信來源：</span>
              <span>○ Gmail (IMAP)</span>
              <span style={{ fontWeight: 700, color: COLORS.backendDark }}>● 本機 Outlook (Classic)</span>
            </div>
            <div style={{ display: "flex", gap: 16, fontSize: 13, color: "#334155" }}>
              <span>☐ 強制重跑已處理項目 (--force)</span>
              <span>☐ 僅搜尋未讀信件</span>
              <span>☑ 寫入 SQLite</span>
              <span>☑ 寫入 Access (.accdb)</span>
              <span>回溯天數: 14</span>
            </div>
          </LabelFrame>

          {/* Action Buttons */}
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 10 }}>
            <div style={{ display: "flex", gap: 8 }}>
              <div
                style={{
                  backgroundColor: p >= 0.18 && p < 0.42 ? COLORS.frontendPrimary : "#E2E8F0",
                  color: p >= 0.18 && p < 0.42 ? "#FFFFFF" : "#0F172A",
                  border: "1px solid #94A3B8",
                  borderRadius: 6,
                  padding: "7px 12px",
                  fontSize: 13,
                  fontWeight: 700,
                }}
              >
                預覽搜尋 (--dry-run)
              </div>
              <div
                style={{
                  backgroundColor: p >= 0.43 && p < 0.72 ? COLORS.backendPrimary : "#E2E8F0",
                  color: p >= 0.43 && p < 0.72 ? "#FFFFFF" : "#0F172A",
                  border: "1px solid #94A3B8",
                  borderRadius: 6,
                  padding: "7px 12px",
                  fontSize: 13,
                  fontWeight: 700,
                }}
              >
                執行一次同步 (--once)
              </div>
              <div
                style={{
                  backgroundColor: watchHighlight ? COLORS.amber : "#E2E8F0",
                  color: "#0F172A",
                  border: "1px solid #94A3B8",
                  borderRadius: 6,
                  padding: "7px 12px",
                  fontSize: 13,
                  fontWeight: 700,
                }}
              >
                開始定時輪詢 (--watch)
              </div>
              <div style={{ backgroundColor: "#F1F5F9", color: "#94A3B8", border: "1px solid #CBD5E1", borderRadius: 6, padding: "7px 10px", fontSize: 13 }}>
                停止輪詢
              </div>
            </div>
            <div style={{ backgroundColor: "#E2E8F0", border: "1px solid #94A3B8", borderRadius: 6, padding: "7px 10px", fontSize: 13 }}>
              開啟 data 資料夾
            </div>
          </div>

          {/* 6-Card Stats */}
          <LabelFrame
            title=" 最近一次同步結果 "
            highlight={onceDone && !watchHighlight}
            highlightColor={COLORS.backendPrimary}
            style={{ marginBottom: 10 }}
          >
            <div style={{ display: "grid", gridTemplateColumns: "repeat(6, 1fr)", gap: 10, textAlign: "center" }}>
              {stats.map(([label, val]) => (
                <div key={label} style={{ backgroundColor: "#F8FAFC", borderRadius: 6, padding: "8px 4px", border: "1px solid #E2E8F0" }}>
                  <div style={{ fontSize: 12.5, color: "#64748B" }}>{label}</div>
                  <div
                    style={{
                      fontSize: 24,
                      fontWeight: 800,
                      color: label === "成功" && onceDone ? "#15803D" : "#0F172A",
                      marginTop: 2,
                    }}
                  >
                    {val}
                  </div>
                </div>
              ))}
            </div>
          </LabelFrame>

          {/* Execution Log */}
          <LabelFrame title=" 執行日誌 " style={{ flex: 1 }}>
            <div
              style={{
                backgroundColor: "#F8FAFC",
                borderRadius: 6,
                padding: 10,
                height: 125,
                fontFamily: FONT_MONO,
                fontSize: 12.5,
                color: "#334155",
                lineHeight: 1.6,
              }}
            >
              {dryRan && (
                <div style={{ color: "#0369A1" }}>
                  [20:52:10] [DRY-RUN] 找到 2 封 TGOS 結果通知信與下載連結（未下載、未寫入）
                </div>
              )}
              {onceStarted && <div>[20:52:18] 備份原始信件至 data/emails/ 並下載成果 CSV...</div>}
              {onceDone && (
                <div style={{ color: "#15803D", fontWeight: 700 }}>
                  [20:52:21] 同步完成：解析 2 筆批次，匯出 parsed CSV/JSON 並寫入 SQLite 與 Access。
                </div>
              )}
            </div>
          </LabelFrame>
        </AppWindow>
      </div>

      {/* Right Callouts */}
      <div style={{ flex: 0.6, display: "flex", flexDirection: "column", justifyContent: "center", gap: 18 }}>
        <CalloutBanner
          variant="info"
          enterFrame={f(0.18)}
          title="1. 先按「預覽搜尋」"
          subtitle="安全檢查信箱連線與符合條件的 TGOS 通知信，不寫入任何檔案。"
        />
        <CalloutBanner
          variant="success"
          enterFrame={f(0.48)}
          title="2. 「執行一次同步」完成入庫"
          subtitle="一鍵完成：備份信件 → 下載 CSV → 解析門牌 → 寫入雙資料庫。"
        />
        <CalloutBanner
          variant="warning"
          enterFrame={f(0.78)}
          title="3. 進階：「開始定時輪詢」"
          subtitle="適合大量案件掛機執行，每隔設定秒數自動檢查新信件。"
        />
      </div>

      <AnimatedCursor waypoints={waypoints} />
    </div>
  );
};
