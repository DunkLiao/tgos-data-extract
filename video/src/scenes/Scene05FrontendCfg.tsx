import React from "react";
import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { AnimatedCursor } from "../components/AnimatedCursor";
import { AppWindow, LabelFrame } from "../components/AppWindow";
import { CalloutBanner } from "../components/CalloutBadge";
import { COLORS, FONT_MONO, FONT_SANS } from "../theme";

export const Scene05FrontendCfg: React.FC<{ durationInFrames: number }> = ({ durationInFrames }) => {
  const frame = useCurrentFrame();
  const p = frame / durationInFrames;

  const notepadOpen = p >= 0.18 && p < 0.44;
  const apiReady = p >= 0.46;
  const csvSelected = p >= 0.68;

  const f = (frac: number) => Math.round(durationInFrames * frac);

  const waypoints = [
    { frame: 0, x: 520, y: 260 },
    { frame: f(0.15), x: 1015, y: 128, click: true }, // 開啟 .env
    { frame: f(0.42), x: 920, y: 128, click: true },  // 重新讀取
    { frame: f(0.64), x: 1005, y: 215, click: true }, // 選擇 CSV 檔案...
    { frame: f(0.95), x: 1005, y: 215 },
  ];

  const btnStyle: React.CSSProperties = {
    backgroundColor: "#E2E8F0",
    border: "1px solid #94A3B8",
    borderRadius: 6,
    padding: "6px 14px",
    fontSize: 14,
    fontWeight: 600,
    color: "#0F172A",
  };

  return (
    <div style={{ flex: 1, display: "flex", gap: 28, padding: "10px 6px", fontFamily: FONT_SANS }}>
      {/* Left: Frontend App Window */}
      <div style={{ flex: 1.55, position: "relative" }}>
        <AppWindow title="TGOS 批次門牌地址自動上傳工具" iconFile="assets/frontend_icon.png">
          <div style={{ fontSize: 22, fontWeight: 800, color: "#0F172A", marginBottom: 14 }}>
            TGOS 批次門牌地址比對 — 自動上傳工具
          </div>

          {/* 1. APIKEY 設定 */}
          <LabelFrame
            title=" 1. APIKEY 設定（讀取自 .env） "
            highlight={p < 0.56}
            highlightColor={COLORS.frontendPrimary}
            style={{ marginBottom: 14 }}
          >
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
              <span
                style={{
                  fontSize: 16,
                  fontWeight: 700,
                  color: apiReady ? "#15803D" : "#B91C1C",
                }}
              >
                {apiReady
                  ? "已讀取 .env（TGOS_APIKEY = abcd****wxyz）"
                  : "未就緒：請先於 .env 填入真實 TGOS_APIKEY"}
              </span>
              <div style={{ display: "flex", gap: 8 }}>
                <div style={btnStyle}>重新讀取</div>
                <div style={btnStyle}>開啟 .env</div>
              </div>
            </div>
          </LabelFrame>

          {/* 2. 選擇門牌 CSV 檔案 */}
          <LabelFrame
            title=" 2. 選擇門牌 CSV 檔案 "
            highlight={p >= 0.56}
            highlightColor={COLORS.frontendPrimary}
            style={{ marginBottom: 14 }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
              <div
                style={{
                  flex: 1,
                  backgroundColor: "#F8FAFC",
                  border: "1px solid #CBD5E1",
                  borderRadius: 6,
                  padding: "7px 12px",
                  fontSize: 14,
                  fontFamily: FONT_MONO,
                  color: "#334155",
                }}
              >
                {csvSelected ? "D:\\TGOS_Uploader\\Address_100.csv" : ""}
              </div>
              <div style={btnStyle}>選擇 CSV 檔案...</div>
            </div>
            <div
              style={{
                marginTop: 8,
                fontSize: 15,
                fontWeight: 700,
                color: csvSelected ? "#15803D" : "#64748B",
              }}
            >
              {csvSelected
                ? "格式正確：共 100 筆地址資料（編碼：utf-8-sig）"
                : "尚未選擇檔案"}
            </div>
          </LabelFrame>

          {/* 3. 上傳參數與操作說明 */}
          <LabelFrame title=" 3. 上傳參數與操作說明 " style={{ marginBottom: 14 }}>
            <div style={{ fontSize: 14, color: "#334155", lineHeight: 1.55 }}>
              • 坐標系統：EPSG:4326 (WGS84) 國際通用 ｜ 比對規則：維持網頁預設值
              <br />• 使用步驟：先按「開啟瀏覽器並登入」→ 完成登入 → 再按「開始上傳並進行批次比對」
            </div>
            <div style={{ marginTop: 8, fontSize: 14, color: "#0F172A" }}>
              ☐ 測試模式（僅自動填表與截圖，不按下「進行批次比對」送出）
            </div>
          </LabelFrame>

          {/* Action Row */}
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginBottom: 12 }}>
            <div style={{ display: "flex", gap: 10 }}>
              <div style={btnStyle}>1. 開啟瀏覽器並登入</div>
              <div style={btnStyle}>2. 開始上傳並進行批次比對</div>
              <div style={btnStyle}>關閉瀏覽器</div>
            </div>
            <div style={btnStyle}>開啟截圖資料夾</div>
          </div>

          {/* Log */}
          <LabelFrame title=" 執行日誌 " style={{ flex: 1 }}>
            <div
              style={{
                backgroundColor: "#F8FAFC",
                border: "1px solid #E2E8F0",
                borderRadius: 6,
                padding: 10,
                height: 118,
                fontFamily: FONT_MONO,
                fontSize: 13,
                color: "#334155",
                lineHeight: 1.6,
              }}
            >
              <div>[20:48:10] 已啟動 TGOS 批次門牌地址自動上傳工具</div>
              {apiReady && <div style={{ color: "#15803D" }}>[20:48:18] 已成功載入 .env 金鑰 (abcd****wxyz)</div>}
              {csvSelected && (
                <div style={{ color: "#15803D" }}>
                  [20:48:24] CSV 驗證通過：Address_100.csv（100 筆 / utf-8-sig）
                </div>
              )}
            </div>
          </LabelFrame>
        </AppWindow>

        {/* Floating Notepad Popup for .env */}
        {notepadOpen && (
          <div
            style={{
              position: "absolute",
              right: 48,
              top: 155,
              width: 470,
              backgroundColor: "#FFFFFF",
              border: "2px solid #0EA5E9",
              borderRadius: 10,
              boxShadow: "0 18px 40px rgba(0,0,0,0.45)",
              overflow: "hidden",
              zIndex: 20,
            }}
          >
            <div
              style={{
                backgroundColor: "#F1F5F9",
                padding: "8px 14px",
                borderBottom: "1px solid #CBD5E1",
                fontSize: 14,
                fontWeight: 700,
                color: "#0F172A",
              }}
            >
              .env — 記事本
            </div>
            <div style={{ padding: "18px 20px", fontFamily: FONT_MONO, fontSize: 16, color: "#0F172A" }}>
              <div>TGOS_APIKEY=abcd<span style={{ backgroundColor: "#0F172A", color: "#0F172A", borderRadius: 4, padding: "0 6px" }}>MASKED_SECRET</span>wxyz</div>
              <div style={{ marginTop: 10, fontSize: 13, color: "#15803D", fontFamily: FONT_SANS }}>
                ✓ Ctrl + S 存檔後，回主程式點「重新讀取」
              </div>
            </div>
          </div>
        )}

        <AnimatedCursor waypoints={waypoints} />
      </div>

      {/* Right: Explanatory Callout Column */}
      <div
        style={{
          flex: 0.72,
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          gap: 20,
        }}
      >
        <CalloutBanner
          variant="info"
          enterFrame={f(0.1)}
          title="1. 金鑰安全遮罩顯示"
          subtitle="填入 .env 並點擊「重新讀取」後，狀態轉為綠字，介面只會顯示前後 4 碼，防止外洩。"
        />
        <CalloutBanner
          variant="success"
          enterFrame={f(0.58)}
          title="2. 即時 CSV 欄位與編碼檢查"
          subtitle="選檔後自動檢查 id 與 Address 欄位及 UTF-8 / Big5 編碼，格式錯誤會立刻紅字提示。"
        />
        <CalloutBanner
          variant="warning"
          enterFrame={f(0.78)}
          title="3. 超過 10,000 筆橘色警告"
          subtitle="TGOS 每日上限為 10,000 筆，若單檔超量會顯示橘色提醒，建議先分批拆檔再上傳。"
        />
      </div>
    </div>
  );
};
