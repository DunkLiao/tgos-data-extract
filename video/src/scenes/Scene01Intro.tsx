import React from "react";
import { Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { COLORS, FONT_SANS } from "../theme";

const MANUAL_STEPS = [
  "1. 手動開啟瀏覽器並登入 TGOS 網頁",
  "2. 複製貼上 APIKEY、切換 EPSG:4326",
  "3. 挑選 CSV、手動點選送出與確認彈窗",
  "4. 苦等通知信，人工翻找信箱下載連結",
  "5. 下載後手動打開 CSV 整理格式",
  "6. 自行拆解分號「;」分隔的多筆候選座標",
];

const AUTO_FEATURES = [
  {
    icon: "assets/frontend_icon.png",
    title: "TGOS_Address_Uploader.exe",
    desc: "協助完成 Google / TGOS 登入，自動填表、選坐標、上傳 CSV 並留存雙截圖",
    color: COLORS.frontendPrimary,
  },
  {
    icon: "assets/backend_icon.png",
    title: "TGOS_Result_Extractor.exe",
    desc: "自動從 Gmail / Classic Outlook 收信、下載解析並匯出 CSV / JSON / SQLite / Access",
    color: COLORS.backendPrimary,
  },
];

export const Scene01Intro: React.FC<{ durationInFrames: number }> = ({ durationInFrames }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = frame / durationInFrames;

  const heroSpring = spring({ frame, fps, config: { damping: 15, stiffness: 120 } });
  const compareIn = interpolate(p, [0.22, 0.34], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div
      style={{
        flex: 1,
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
        padding: "10px 8px",
        fontFamily: FONT_SANS,
      }}
    >
      {/* Hero Header */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          backgroundColor: COLORS.bgCard,
          border: `1px solid ${COLORS.borderSubtle}`,
          borderRadius: 18,
          padding: "26px 36px",
          transform: `translateY(${(1 - heroSpring) * 20}px)`,
        }}
      >
        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <span
              style={{
                backgroundColor: COLORS.frontendGlow,
                color: COLORS.frontendPrimary,
                border: `1px solid ${COLORS.frontendPrimary}`,
                borderRadius: 999,
                padding: "4px 14px",
                fontSize: 16,
                fontWeight: 700,
              }}
            >
              Windows 桌面自動化完整教學
            </span>
          </div>
          <h1 style={{ margin: 0, fontSize: 44, fontWeight: 800, letterSpacing: 0.5 }}>
            TGOS 批次門牌地址定位自動化工具組
          </h1>
          <div style={{ display: "flex", gap: 14, marginTop: 4 }}>
            {[
              "免寫程式 .exe 即開即用",
              "自動上傳＋留存截圖",
              "自動收信解析＋雙資料庫",
            ].map((pill, i) => {
              const s = spring({
                frame: Math.max(0, frame - (12 + i * 8)),
                fps,
                config: { damping: 14, stiffness: 130 },
              });
              return (
                <div
                  key={pill}
                  style={{
                    backgroundColor: "rgba(30, 45, 74, 0.9)",
                    border: "1px solid rgba(148, 163, 184, 0.3)",
                    borderRadius: 10,
                    padding: "8px 16px",
                    fontSize: 18,
                    fontWeight: 600,
                    color: "#E2E8F0",
                    transform: `scale(${0.88 + 0.12 * s})`,
                  }}
                >
                  ✓ {pill}
                </div>
              );
            })}
          </div>
        </div>

        {/* Dual App Icons */}
        <div style={{ display: "flex", alignItems: "center", gap: 22 }}>
          <div
            style={{
              padding: 14,
              borderRadius: 20,
              backgroundColor: "rgba(14, 165, 233, 0.12)",
              border: `1px solid ${COLORS.frontendPrimary}55`,
            }}
          >
            <Img
              src={staticFile("assets/frontend_icon.png")}
              style={{ width: 92, height: 92, objectFit: "contain" }}
            />
          </div>
          <div style={{ fontSize: 32, color: COLORS.textMuted, fontWeight: 700 }}>→</div>
          <div
            style={{
              padding: 14,
              borderRadius: 20,
              backgroundColor: "rgba(16, 185, 129, 0.12)",
              border: `1px solid ${COLORS.backendPrimary}55`,
            }}
          >
            <Img
              src={staticFile("assets/backend_icon.png")}
              style={{ width: 92, height: 92, objectFit: "contain" }}
            />
          </div>
        </div>
      </div>

      {/* Side-by-Side Pain vs Solution Comparison */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "1fr 1fr",
          gap: 28,
          flex: 1,
          marginTop: 22,
          opacity: compareIn,
        }}
      >
        {/* Left: Traditional Manual */}
        <div
          style={{
            backgroundColor: "rgba(69, 10, 10, 0.35)",
            border: `2px solid ${COLORS.red}66`,
            borderRadius: 16,
            padding: "24px 28px",
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
            <span style={{ fontSize: 26, fontWeight: 800, color: "#FCA5A5" }}>
              ✕ 過去：傳統人工操作
            </span>
            <span style={{ fontSize: 16, color: "#FECACA" }}>耗時繁瑣・容易出錯</span>
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 13, marginTop: 12 }}>
            {MANUAL_STEPS.map((st, idx) => {
              const strike = interpolate(p, [0.36 + idx * 0.04, 0.42 + idx * 0.04], [0, 1], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
              });
              return (
                <div
                  key={st}
                  style={{
                    backgroundColor: "rgba(15, 23, 42, 0.65)",
                    borderRadius: 10,
                    padding: "11px 16px",
                    fontSize: 20,
                    color: strike > 0.5 ? "#94A3B8" : "#F1F5F9",
                    textDecoration: strike > 0.5 ? "line-through" : "none",
                    borderLeft: `4px solid ${COLORS.red}`,
                  }}
                >
                  {st}
                </div>
              );
            })}
          </div>
        </div>

        {/* Right: Automated Suite */}
        <div
          style={{
            backgroundColor: "rgba(8, 47, 73, 0.4)",
            border: `2px solid ${COLORS.frontendPrimary}88`,
            borderRadius: 16,
            padding: "24px 28px",
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
            <span style={{ fontSize: 26, fontWeight: 800, color: "#7DD3FC" }}>
              ✓ 現在：兩支自動化執行檔
            </span>
            <span style={{ fontSize: 16, color: "#BAE6FD" }}>一鍵執行・標準化入庫</span>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 18, marginTop: 12 }}>
            {AUTO_FEATURES.map((item) => (
              <div
                key={item.title}
                style={{
                  backgroundColor: COLORS.bgCard,
                  border: `1.5px solid ${item.color}88`,
                  borderRadius: 14,
                  padding: "18px 20px",
                  display: "flex",
                  alignItems: "center",
                  gap: 18,
                }}
              >
                <Img
                  src={staticFile(item.icon)}
                  style={{ width: 64, height: 64, flexShrink: 0, objectFit: "contain" }}
                />
                <div>
                  <div style={{ fontSize: 22, fontWeight: 800, color: item.color }}>
                    {item.title}
                  </div>
                  <div style={{ fontSize: 18, color: "#E2E8F0", marginTop: 6, lineHeight: 1.45 }}>
                    {item.desc}
                  </div>
                </div>
              </div>
            ))}

            <div
              style={{
                backgroundColor: "rgba(16, 185, 129, 0.14)",
                border: `1px solid ${COLORS.backendPrimary}66`,
                borderRadius: 12,
                padding: "14px 18px",
                fontSize: 19,
                color: "#A7F3D0",
                fontWeight: 600,
              }}
            >
              ⏱ 10 分鐘學會：事前準備 → 前端上傳 → 後端解析 → 救援排錯
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
