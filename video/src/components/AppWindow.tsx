import React from "react";
import { Img, staticFile } from "remotion";
import { COLORS, FONT_SANS } from "../theme";

interface AppWindowProps {
  title: string;
  iconFile: string;
  width?: number | string;
  height?: number | string;
  scale?: number;
  translateX?: number;
  translateY?: number;
  children: React.ReactNode;
}

export const AppWindow: React.FC<AppWindowProps> = ({
  title,
  iconFile,
  width = "100%",
  height = "100%",
  scale = 1,
  translateX = 0,
  translateY = 0,
  children,
}) => {
  return (
    <div
      style={{
        width,
        height,
        backgroundColor: COLORS.winBg,
        borderRadius: 12,
        border: "1px solid #94A3B8",
        boxShadow: "0 20px 50px rgba(0, 0, 0, 0.5)",
        overflow: "hidden",
        display: "flex",
        flexDirection: "column",
        fontFamily: FONT_SANS,
        color: COLORS.winText,
        transform: `translate(${translateX}px, ${translateY}px) scale(${scale})`,
        transformOrigin: "center center",
      }}
    >
      {/* Windows 11 Title Bar */}
      <div
        style={{
          height: 40,
          backgroundColor: "#FFFFFF",
          borderBottom: "1px solid #E2E8F0",
          padding: "0 14px",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          flexShrink: 0,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <Img
            src={staticFile(iconFile)}
            style={{ width: 22, height: 22, borderRadius: 5, objectFit: "contain" }}
          />
          <span style={{ fontSize: 15, fontWeight: 600, color: "#0F172A" }}>{title}</span>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: 18, color: "#475569", fontSize: 14 }}>
          <span>—</span>
          <span>□</span>
          <span>✕</span>
        </div>
      </div>

      {/* Tkinter Interior */}
      <div style={{ flex: 1, padding: 18, display: "flex", flexDirection: "column", overflow: "hidden" }}>
        {children}
      </div>
    </div>
  );
};

interface LabelFrameProps {
  title: string;
  highlight?: boolean;
  highlightColor?: string;
  children: React.ReactNode;
  style?: React.CSSProperties;
}

export const LabelFrame: React.FC<LabelFrameProps> = ({
  title,
  highlight = false,
  highlightColor = COLORS.frontendPrimary,
  children,
  style,
}) => {
  return (
    <div
      style={{
        position: "relative",
        border: `2px solid ${highlight ? highlightColor : "#CBD5E1"}`,
        borderRadius: 8,
        backgroundColor: "#FFFFFF",
        padding: "16px 14px 12px 14px",
        boxShadow: highlight ? `0 0 0 4px ${highlightColor}26` : "none",
        ...style,
      }}
    >
      <div
        style={{
          position: "absolute",
          top: -11,
          left: 12,
          backgroundColor: "#FFFFFF",
          padding: "0 8px",
          fontSize: 14,
          fontWeight: 700,
          color: highlight ? highlightColor : "#334155",
        }}
      >
        {title}
      </div>
      {children}
    </div>
  );
};
