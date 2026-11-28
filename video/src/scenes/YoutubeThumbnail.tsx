import React from "react";
import { AbsoluteFill, Img, staticFile } from "remotion";
import { COLORS, FONT_MONO, FONT_SANS } from "../theme";

export const YoutubeThumbnail: React.FC = () => {
  return (
    <AbsoluteFill
      style={{
        width: 1280,
        height: 720,
        background: `linear-gradient(135deg, #070D1A 0%, #0F1D36 55%, #091324 100%)`,
        fontFamily: FONT_SANS,
        color: COLORS.textMain,
        overflow: "hidden",
        padding: "48px 54px",
        display: "flex",
        flexDirection: "row",
        alignItems: "center",
        justifyContent: "space-between",
      }}
    >
      {/* Subtle coordinate grid */}
      <svg
        width={1280}
        height={720}
        style={{ position: "absolute", inset: 0, opacity: 0.16, pointerEvents: "none" }}
      >
        <defs>
          <pattern id="thumbGrid" width="56" height="56" patternUnits="userSpaceOnUse">
            <path d="M 56 0 L 0 0 0 56" fill="none" stroke="#334155" strokeWidth="1" />
          </pattern>
        </defs>
        <rect width="1280" height="720" fill="url(#thumbGrid)" />
      </svg>

      {/* Soft radial accents (CSS only, no blur filters) */}
      <div
        style={{
          position: "absolute",
          left: -120,
          top: -120,
          width: 620,
          height: 620,
          background: "radial-gradient(circle, rgba(14,165,233,0.18) 0%, rgba(14,165,233,0) 70%)",
          pointerEvents: "none",
        }}
      />
      <div
        style={{
          position: "absolute",
          right: -80,
          bottom: -100,
          width: 580,
          height: 580,
          background: "radial-gradient(circle, rgba(16,185,129,0.18) 0%, rgba(16,185,129,0) 70%)",
          pointerEvents: "none",
        }}
      />

      {/* Subtle geospatial coordinate watermark */}
      <div
        style={{
          position: "absolute",
          top: 22,
          right: 54,
          fontFamily: FONT_MONO,
          fontSize: 15,
          color: "rgba(148, 163, 184, 0.45)",
          letterSpacing: 0.8,
        }}
      >
        EPSG:4326 · 24.9985°N 121.4871°E
      </div>

      {/* Left Column (~58%) */}
      <div
        style={{
          width: "58%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          gap: 24,
          zIndex: 2,
        }}
      >
        {/* Eyebrow Badge */}
        <div style={{ display: "flex" }}>
          <div
            style={{
              backgroundColor: "rgba(245, 158, 11, 0.18)",
              border: `2px solid ${COLORS.amber}`,
              color: "#FDE68A",
              borderRadius: 999,
              padding: "8px 22px",
              fontSize: 22,
              fontWeight: 800,
              letterSpacing: 0.5,
            }}
          >
            Windows 免安裝 .exe ｜ 完整教學
          </div>
        </div>

        {/* Hero 2-line Title */}
        <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
          <div
            style={{
              fontSize: 76,
              fontWeight: 900,
              lineHeight: 1.12,
              color: "#FFFFFF",
              letterSpacing: 1,
              textShadow: "0 6px 24px rgba(0, 0, 0, 0.5)",
            }}
          >
            TGOS 批次門牌
          </div>
          <div
            style={{
              fontSize: 76,
              fontWeight: 900,
              lineHeight: 1.12,
              color: "#38BDF8",
              letterSpacing: 1,
              textShadow: "0 6px 24px rgba(14, 165, 233, 0.35)",
            }}
          >
            全自動定位工具
          </div>
        </div>

        {/* Concise Value Line */}
        <div
          style={{
            fontSize: 26,
            fontWeight: 700,
            color: "#E2E8F0",
            backgroundColor: "rgba(15, 23, 42, 0.72)",
            borderLeft: `5px solid ${COLORS.frontendPrimary}`,
            padding: "12px 18px",
            borderRadius: "0 10px 10px 0",
          }}
        >
          自動上傳 CSV → 自動收信解析 → 一鍵入庫
        </div>

        {/* 3 Crisp Pill Badges */}
        <div style={{ display: "flex", flexWrap: "wrap", gap: 12, marginTop: 4 }}>
          {["✓ 自動截圖留存", "✓ Gmail / Outlook", "✓ SQLite / Access"].map((pill) => (
            <div
              key={pill}
              style={{
                backgroundColor: "rgba(30, 45, 74, 0.92)",
                border: "1.5px solid rgba(148, 163, 184, 0.38)",
                borderRadius: 10,
                padding: "9px 16px",
                fontSize: 19,
                fontWeight: 700,
                color: "#F8FAFC",
              }}
            >
              {pill}
            </div>
          ))}
        </div>
      </div>

      {/* Right Column (~39%), shifted slightly upward to keep bottom-right safe for YouTube duration badge */}
      <div
        style={{
          width: "39%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          paddingBottom: 38,
          gap: 14,
          zIndex: 2,
        }}
      >
        {/* Card 1: Frontend */}
        <div
          style={{
            backgroundColor: "rgba(17, 28, 51, 0.95)",
            border: `2.5px solid ${COLORS.frontendPrimary}`,
            borderRadius: 18,
            padding: "20px 22px",
            display: "flex",
            alignItems: "center",
            gap: 18,
            boxShadow: "0 14px 32px rgba(0, 0, 0, 0.45)",
          }}
        >
          <div
            style={{
              padding: 10,
              borderRadius: 16,
              backgroundColor: "rgba(14, 165, 233, 0.14)",
              border: `1px solid ${COLORS.frontendPrimary}55`,
              flexShrink: 0,
            }}
          >
            <Img
              src={staticFile("assets/frontend_icon.png")}
              style={{ width: 82, height: 82, objectFit: "contain" }}
            />
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
            <div
              style={{
                fontSize: 17,
                fontWeight: 800,
                color: "#38BDF8",
                letterSpacing: 0.6,
              }}
            >
              STEP 1 自動上傳
            </div>
            <div
              style={{
                fontSize: 22,
                fontWeight: 800,
                fontFamily: FONT_MONO,
                color: "#FFFFFF",
              }}
            >
              Address_Uploader.exe
            </div>
            <div style={{ fontSize: 16, color: "#CBD5E1" }}>
              CDP 9333 登入・自動填表與截圖
            </div>
          </div>
        </div>

        {/* Center Connector */}
        <div style={{ display: "flex", justifyContent: "center" }}>
          <div
            style={{
              backgroundColor: "rgba(15, 23, 42, 0.95)",
              border: "1.5px solid rgba(148, 163, 184, 0.4)",
              borderRadius: 999,
              padding: "6px 22px",
              fontSize: 18,
              fontWeight: 800,
              color: "#FDE68A",
              letterSpacing: 1,
            }}
          >
            ↓ 全自動串接 ↓
          </div>
        </div>

        {/* Card 2: Backend */}
        <div
          style={{
            backgroundColor: "rgba(17, 28, 51, 0.95)",
            border: `2.5px solid ${COLORS.backendPrimary}`,
            borderRadius: 18,
            padding: "20px 22px",
            display: "flex",
            alignItems: "center",
            gap: 18,
            boxShadow: "0 14px 32px rgba(0, 0, 0, 0.45)",
          }}
        >
          <div
            style={{
              padding: 10,
              borderRadius: 16,
              backgroundColor: "rgba(16, 185, 129, 0.14)",
              border: `1px solid ${COLORS.backendPrimary}55`,
              flexShrink: 0,
            }}
          >
            <Img
              src={staticFile("assets/backend_icon.png")}
              style={{ width: 82, height: 82, objectFit: "contain" }}
            />
          </div>
          <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
            <div
              style={{
                fontSize: 17,
                fontWeight: 800,
                color: "#34D399",
                letterSpacing: 0.6,
              }}
            >
              STEP 2 收信解析
            </div>
            <div
              style={{
                fontSize: 22,
                fontWeight: 800,
                fontFamily: FONT_MONO,
                color: "#FFFFFF",
              }}
            >
              Result_Extractor.exe
            </div>
            <div style={{ fontSize: 16, color: "#CBD5E1" }}>
              自動下載 CSV・匯出與雙資料庫
            </div>
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};
