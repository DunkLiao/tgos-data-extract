import React from "react";
import { useCurrentFrame, useVideoConfig } from "remotion";
import { AnimatedCursor } from "../components/AnimatedCursor";
import { AppWindow, LabelFrame } from "../components/AppWindow";
import { CalloutBanner } from "../components/CalloutBadge";
import { COLORS, FONT_MONO, FONT_SANS } from "../theme";

export const Scene07FrontendSubmit: React.FC<{ durationInFrames: number }> = ({ durationInFrames }) => {
  const frame = useCurrentFrame();
  const p = frame / durationInFrames;
  const f = (frac: number) => Math.round(durationInFrames * frac);

  const dryUnchecked = p >= 0.14;
  const confirmDialog = p >= 0.30 && p < 0.45;
  const resultDialog = p >= 0.46 && p < 0.60;
  const uploadDone = p >= 0.56;
  const showScreenshots = p >= 0.68;

  const waypoints = [
    { frame: 0, x: 300, y: 200 },
    { frame: f(0.12), x: 75, y: 382, click: true },  // 取消測試模式
    { frame: f(0.24), x: 350, y: 446, click: true }, // 2. 開始上傳
    { frame: f(0.68), x: 790, y: 446, click: true }, // 開啟截圖資料夾
    { frame: f(0.88), x: 540, y: 446, click: true }, // 關閉瀏覽器
  ];

  return (
    <div style={{ flex: 1, display: "grid", gridTemplateColumns: "1.1fr 0.9fr", gap: 24, padding: "10px 6px", fontFamily: FONT_SANS, position: "relative" }}>
      {/* Left: Frontend Window */}
      <AppWindow title="TGOS 批次門牌地址自動上傳工具" iconFile="assets/frontend_icon.png">
        <div style={{ fontSize: 19, fontWeight: 800, color: "#0F172A", marginBottom: 10 }}>
          TGOS 批次門牌地址比對 — 自動上傳工具
        </div>

        <LabelFrame title=" 3. 上傳參數與操作說明 " style={{ marginBottom: 12 }}>
          <div style={{ fontSize: 14, color: "#334155" }}>
            • 坐標系統：EPSG:4326 (WGS84) 國際通用 ｜ 門牌檔：Address_100.csv
          </div>
          <div
            style={{
              marginTop: 8,
              padding: "7px 10px",
              borderRadius: 6,
              backgroundColor: "#F8FAFC",
              border: "1px solid #CBD5E1",
              fontSize: 14,
              fontWeight: 700,
              color: "#0F172A",
            }}
          >
            {dryUnchecked ? "☐" : "☑"} 測試模式（取消勾選 → 執行正式批次送出）
          </div>
        </LabelFrame>

        <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 12 }}>
          <div style={{ display: "flex", gap: 8 }}>
            <div style={{ backgroundColor: "#E2E8F0", border: "1px solid #94A3B8", borderRadius: 6, padding: "7px 10px", fontSize: 13, fontWeight: 600 }}>
              1. 開啟瀏覽器並登入
            </div>
            <div
              style={{
                backgroundColor: p >= 0.22 && p < 0.6 ? COLORS.frontendPrimary : "#E2E8F0",
                color: p >= 0.22 && p < 0.6 ? "#FFFFFF" : "#0F172A",
                border: "1px solid #94A3B8",
                borderRadius: 6,
                padding: "7px 12px",
                fontSize: 13,
                fontWeight: 700,
              }}
            >
              2. 開始上傳並進行批次比對
            </div>
            <div
              style={{
                backgroundColor: p >= 0.85 ? COLORS.amber : "#E2E8F0",
                color: "#0F172A",
                border: "1px solid #94A3B8",
                borderRadius: 6,
                padding: "7px 10px",
                fontSize: 13,
                fontWeight: 600,
              }}
            >
              關閉瀏覽器
            </div>
          </div>
          <div
            style={{
              backgroundColor: showScreenshots ? COLORS.frontendPrimary : "#E2E8F0",
              color: showScreenshots ? "#FFFFFF" : "#0F172A",
              border: "1px solid #94A3B8",
              borderRadius: 6,
              padding: "7px 10px",
              fontSize: 13,
              fontWeight: 700,
            }}
          >
            開啟截圖資料夾
          </div>
        </div>

        <LabelFrame title=" 執行日誌 " style={{ flex: 1 }}>
          <div
            style={{
              backgroundColor: "#F8FAFC",
              borderRadius: 6,
              padding: 12,
              height: 210,
              fontFamily: FONT_MONO,
              fontSize: 13.5,
              color: "#334155",
              lineHeight: 1.65,
            }}
          >
            <div>[20:50:02] 自動填入 APIKEY 與 EPSG:4326，掛載 Address_100.csv</div>
            <div>[20:50:04] 已儲存送出前截圖：tgos_pre_submit_20261128.png</div>
            {p >= 0.30 && <div>[20:50:05] 點擊「進行批次比對」，偵測確認彈窗 → 自動按確定</div>}
            {p >= 0.46 && <div>[20:50:08] 偵測 TGOS 結果彈窗 → 自動按確定</div>}
            {uploadDone && (
              <>
                <div>[20:50:09] 已儲存結果截圖：tgos_result_20261128.png</div>
                <div style={{ color: "#15803D", fontWeight: 700 }}>
                  [20:50:09] 狀態：上傳成功（請靜待 TGOS 寄發結果通知信）
                </div>
              </>
            )}
          </div>
        </LabelFrame>
      </AppWindow>

      {/* Right: Automated Dialogs -> Dual Screenshot Cards */}
      <div style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 16 }}>
        {/* Dialog Simulation Card */}
        <div
          style={{
            backgroundColor: COLORS.bgCard,
            border: `1px solid ${COLORS.borderSubtle}`,
            borderRadius: 14,
            padding: "20px 24px",
          }}
        >
          <div style={{ fontSize: 20, fontWeight: 800, color: COLORS.frontendPrimary, marginBottom: 14 }}>
            全自動彈窗處理流程
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            <div
              style={{
                backgroundColor: confirmDialog ? "rgba(14, 165, 233, 0.22)" : COLORS.bgSurface,
                border: `1.5px solid ${confirmDialog ? COLORS.frontendPrimary : COLORS.borderSubtle}`,
                borderRadius: 10,
                padding: "12px 16px",
                fontSize: 17,
              }}
            >
              1. 確認送出彈窗 → <strong style={{ color: "#7DD3FC" }}>自動點擊「確定」</strong>
            </div>
            <div
              style={{
                backgroundColor: resultDialog ? "rgba(16, 185, 129, 0.22)" : COLORS.bgSurface,
                border: `1.5px solid ${resultDialog ? COLORS.backendPrimary : COLORS.borderSubtle}`,
                borderRadius: 10,
                padding: "12px 16px",
                fontSize: 17,
              }}
            >
              2. 批次比對受理結果彈窗 → <strong style={{ color: "#6EE7B7" }}>自動點擊「確定」</strong>
            </div>
          </div>
        </div>

        {/* Dual Screenshots Preview */}
        <div
          style={{
            flex: 1,
            backgroundColor: COLORS.bgCard,
            border: `2px solid ${showScreenshots ? COLORS.frontendPrimary : COLORS.borderSubtle}`,
            borderRadius: 14,
            padding: "18px 22px",
            opacity: showScreenshots ? 1 : 0.35,
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
          }}
        >
          <div style={{ fontSize: 19, fontWeight: 800, color: "#E2E8F0" }}>
            📁 screenshots/ 自動留存雙截圖
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 14, marginTop: 10 }}>
            {[
              { name: "tgos_pre_submit_*.png", label: "送出前填表確認截圖", badge: "PRE-SUBMIT" },
              { name: "tgos_result_*.png", label: "送出後受理結果截圖", badge: "RESULT" },
            ].map((item) => (
              <div
                key={item.name}
                style={{
                  backgroundColor: COLORS.bgSurface,
                  border: "1px solid #334155",
                  borderRadius: 10,
                  padding: 14,
                }}
              >
                <div style={{ fontSize: 13, fontWeight: 700, color: COLORS.frontendPrimary }}>{item.badge}</div>
                <div style={{ fontSize: 14, fontFamily: FONT_MONO, color: "#F8FAFC", marginTop: 6 }}>
                  {item.name}
                </div>
                <div style={{ fontSize: 14, color: COLORS.textMuted, marginTop: 6 }}>{item.label}</div>
              </div>
            ))}
          </div>

          <CalloutBanner
            variant="info"
            enterFrame={f(0.84)}
            title="操作完成後請點「關閉瀏覽器」"
            subtitle="乾淨釋放 CDP 9333 瀏覽器程序，接著等待 TGOS 寄出結果通知信。"
          />
        </div>
      </div>

      <AnimatedCursor waypoints={waypoints} />
    </div>
  );
};
