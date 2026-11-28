import React from "react";
import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { AnimatedCursor } from "../components/AnimatedCursor";
import { AppWindow, LabelFrame } from "../components/AppWindow";
import { CalloutBanner } from "../components/CalloutBadge";
import { COLORS, FONT_MONO, FONT_SANS } from "../theme";

export const Scene06FrontendDryRun: React.FC<{ durationInFrames: number }> = ({ durationInFrames }) => {
  const frame = useCurrentFrame();
  const p = frame / durationInFrames;

  const f = (frac: number) => Math.round(durationInFrames * frac);

  const dryChecked = p >= 0.18;
  const browserOpen = p >= 0.36;
  const loggedIn = p >= 0.62;
  const formFilled = p >= 0.80;

  const waypoints = [
    { frame: 0, x: 400, y: 200 },
    { frame: f(0.16), x: 75, y: 382, click: true }, // 測試模式 checkbox
    { frame: f(0.34), x: 145, y: 446, click: true }, // 1. 開啟瀏覽器並登入
    { frame: f(0.76), x: 350, y: 446, click: true }, // 2. 開始上傳並進行批次比對
    { frame: f(0.95), x: 350, y: 446 },
  ];

  return (
    <div style={{ flex: 1, display: "grid", gridTemplateColumns: "1fr 1fr", gap: 24, padding: "10px 6px", fontFamily: FONT_SANS, position: "relative" }}>
      {/* Left: Frontend Tool */}
      <div style={{ position: "relative" }}>
        <AppWindow title="TGOS 批次門牌地址自動上傳工具" iconFile="assets/frontend_icon.png">
          <div style={{ fontSize: 19, fontWeight: 800, color: "#0F172A", marginBottom: 10 }}>
            TGOS 批次門牌地址比對 — 自動上傳工具
          </div>

          <LabelFrame title=" 1. APIKEY 與 2. 門牌 CSV " style={{ marginBottom: 10 }}>
            <div style={{ fontSize: 14, color: "#15803D", fontWeight: 700 }}>
              ✓ APIKEY 已就緒 (abcd****wxyz) ｜ Address_100.csv (100 筆)
            </div>
          </LabelFrame>

          <LabelFrame
            title=" 3. 上傳參數與操作說明 "
            highlight={p < 0.32}
            highlightColor={COLORS.frontendPrimary}
            style={{ marginBottom: 12 }}
          >
            <div style={{ fontSize: 14, color: "#334155", lineHeight: 1.5 }}>
              • 坐標系統：<strong style={{ color: COLORS.frontendDark }}>EPSG:4326 (WGS84) 國際通用</strong>
            </div>
            <div
              style={{
                marginTop: 10,
                padding: "8px 10px",
                borderRadius: 6,
                backgroundColor: dryChecked ? "#E0F2FE" : "#F8FAFC",
                border: dryChecked ? `1.5px solid ${COLORS.frontendPrimary}` : "1px solid #CBD5E1",
                fontSize: 14,
                fontWeight: 700,
                color: "#0F172A",
              }}
            >
              {dryChecked ? "☑" : "☐"} 測試模式（僅自動填表與截圖，不按下「進行批次比對」送出）
            </div>
          </LabelFrame>

          <div style={{ display: "flex", gap: 8, marginBottom: 12 }}>
            <div
              style={{
                backgroundColor: p >= 0.30 && p < 0.55 ? "#0EA5E9" : "#E2E8F0",
                color: p >= 0.30 && p < 0.55 ? "#FFFFFF" : "#0F172A",
                border: "1px solid #94A3B8",
                borderRadius: 6,
                padding: "8px 12px",
                fontSize: 13,
                fontWeight: 700,
              }}
            >
              1. 開啟瀏覽器並登入
            </div>
            <div
              style={{
                backgroundColor: p >= 0.72 ? "#0EA5E9" : "#E2E8F0",
                color: p >= 0.72 ? "#FFFFFF" : "#0F172A",
                border: "1px solid #94A3B8",
                borderRadius: 6,
                padding: "8px 12px",
                fontSize: 13,
                fontWeight: 700,
              }}
            >
              2. 開始上傳並進行批次比對
            </div>
          </div>

          <LabelFrame title=" 執行日誌 " style={{ flex: 1 }}>
            <div
              style={{
                backgroundColor: "#F8FAFC",
                borderRadius: 6,
                padding: 10,
                height: 155,
                fontFamily: FONT_MONO,
                fontSize: 13,
                color: "#334155",
                lineHeight: 1.6,
              }}
            >
              {browserOpen && <div>[20:49:02] 啟動本機 Chrome (CDP 埠 9333)...</div>}
              {loggedIn && <div style={{ color: "#15803D" }}>[20:49:15] 偵測到已登入 TGOS 會員</div>}
              {formFilled && (
                <>
                  <div>[20:49:21] 自動填入 APIKEY、選取 EPSG:4326、掛載 CSV</div>
                  <div style={{ color: "#0369A1", fontWeight: 700 }}>
                    [20:49:23] 狀態：測試模式完成（已存 pre_submit 截圖）
                  </div>
                </>
              )}
            </div>
          </LabelFrame>
        </AppWindow>
      </div>

      {/* Right: Simulated Chrome Browser (CDP 9333) */}
      <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
        <div
          style={{
            flex: 1,
            backgroundColor: "#FFFFFF",
            borderRadius: 12,
            border: "1px solid #64748B",
            overflow: "hidden",
            display: "flex",
            flexDirection: "column",
            opacity: browserOpen ? 1 : 0.25,
          }}
        >
          {/* Chrome Address Bar */}
          <div
            style={{
              backgroundColor: "#E2E8F0",
              padding: "10px 14px",
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              borderBottom: "1px solid #CBD5E1",
            }}
          >
            <div
              style={{
                backgroundColor: "#FFFFFF",
                borderRadius: 999,
                padding: "5px 16px",
                fontSize: 14,
                fontFamily: FONT_MONO,
                color: "#334155",
                flex: 1,
                marginRight: 12,
              }}
            >
              https://www.tgos.tw/TGOS/Addr/Compare
            </div>
            <span
              style={{
                backgroundColor: loggedIn ? "#DCFCE7" : "#FEF3C7",
                color: loggedIn ? "#166534" : "#92400E",
                padding: "4px 10px",
                borderRadius: 6,
                fontSize: 13,
                fontWeight: 700,
              }}
            >
              {loggedIn ? "● 會員已登入" : "請手動完成登入"}
            </span>
          </div>

          {/* TGOS Page Content */}
          <div style={{ padding: 20, flex: 1, color: "#1E293B", display: "flex", flexDirection: "column", gap: 14 }}>
            <div style={{ fontSize: 19, fontWeight: 800, color: "#0B4F8A" }}>
              內政部 TGOS 全國門牌地址定位服務 — 批次比對
            </div>

            {!loggedIn && browserOpen ? (
              <div
                style={{
                  marginTop: 12,
                  backgroundColor: "#F8FAFC",
                  border: "2px dashed #0EA5E9",
                  borderRadius: 10,
                  padding: 20,
                  textAlign: "center",
                }}
              >
                <div style={{ fontSize: 18, fontWeight: 700 }}>Google / TGOS 會員登入視窗</div>
                <div style={{ fontSize: 15, color: "#64748B", marginTop: 6 }}>
                  一般正常 Chrome 視窗（無自動化旗標），第三方登入正常運作
                </div>
              </div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", backgroundColor: "#F1F5F9", padding: "10px 14px", borderRadius: 8 }}>
                  <span style={{ fontSize: 14, fontWeight: 700 }}>APIKEY：</span>
                  <span style={{ fontFamily: FONT_MONO, fontSize: 15, color: formFilled ? "#0369A1" : "#94A3B8" }}>
                    {formFilled ? "abcd****************wxyz" : "等待自動填入..."}
                  </span>
                </div>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", backgroundColor: "#F1F5F9", padding: "10px 14px", borderRadius: 8 }}>
                  <span style={{ fontSize: 14, fontWeight: 700 }}>坐標系統：</span>
                  <span style={{ fontFamily: FONT_MONO, fontSize: 15, color: formFilled ? "#0369A1" : "#94A3B8" }}>
                    {formFilled ? "EPSG:4326 (WGS84)" : "預設值"}
                  </span>
                </div>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", backgroundColor: "#F1F5F9", padding: "10px 14px", borderRadius: 8 }}>
                  <span style={{ fontSize: 14, fontWeight: 700 }}>門牌檔案：</span>
                  <span style={{ fontFamily: FONT_MONO, fontSize: 15, color: formFilled ? "#15803D" : "#94A3B8" }}>
                    {formFilled ? "Address_100.csv (已掛載)" : "未選擇檔案"}
                  </span>
                </div>
                {formFilled && (
                  <div
                    style={{
                      marginTop: 6,
                      backgroundColor: "#E0F2FE",
                      border: "1.5px solid #0EA5E9",
                      borderRadius: 8,
                      padding: "10px 14px",
                      fontSize: 15,
                      fontWeight: 700,
                      color: "#0369A1",
                      textAlign: "center",
                    }}
                  >
                    ✓ 測試模式：已填表並截圖，不按下送出按鈕
                  </div>
                )}
              </div>
            )}
          </div>
        </div>

        <CalloutBanner
          variant="danger"
          enterFrame={f(0.55)}
          title="⚠ 登入完成後，請勿關閉瀏覽器視窗！"
          subtitle="工具會直接沿用同一個 CDP 9333 瀏覽器視窗完成後續填表與上傳。"
        />
      </div>

      <AnimatedCursor waypoints={waypoints} />
    </div>
  );
};
