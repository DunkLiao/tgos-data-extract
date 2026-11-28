import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { COLORS, FONT_SANS } from "../theme";

interface CalloutBannerProps {
  title: string;
  subtitle?: string;
  variant?: "warning" | "info" | "success" | "danger";
  enterFrame?: number;
  style?: React.CSSProperties;
}

const VARIANT_MAP = {
  warning: { bg: "#451A03", border: COLORS.amber, badge: COLORS.amber, text: "#FEF3C7" },
  info: { bg: "#082F49", border: COLORS.frontendPrimary, badge: COLORS.frontendPrimary, text: "#E0F2FE" },
  success: { bg: "#022C22", border: COLORS.backendPrimary, badge: COLORS.backendPrimary, text: "#D1FAE5" },
  danger: { bg: "#450A0A", border: COLORS.red, badge: COLORS.red, text: "#FEE2E2" },
};

export const CalloutBanner: React.FC<CalloutBannerProps> = ({
  title,
  subtitle,
  variant = "info",
  enterFrame = 0,
  style,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const palette = VARIANT_MAP[variant];

  const pop = spring({
    frame: Math.max(0, frame - enterFrame),
    fps,
    config: { damping: 14, stiffness: 150 },
  });
  const opacity = interpolate(frame, [enterFrame, enterFrame + 8], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div
      style={{
        backgroundColor: palette.bg,
        border: `2px solid ${palette.border}`,
        borderRadius: 12,
        padding: "14px 20px",
        boxShadow: "0 12px 28px rgba(0, 0, 0, 0.4)",
        fontFamily: FONT_SANS,
        opacity,
        transform: `scale(${0.92 + 0.08 * pop})`,
        ...style,
      }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
        <div
          style={{
            width: 10,
            height: 10,
            borderRadius: "50%",
            backgroundColor: palette.badge,
            flexShrink: 0,
          }}
        />
        <span style={{ fontSize: 20, fontWeight: 700, color: palette.text }}>{title}</span>
      </div>
      {subtitle ? (
        <div style={{ fontSize: 16, color: palette.text, opacity: 0.9, marginTop: 6, paddingLeft: 20 }}>
          {subtitle}
        </div>
      ) : null}
    </div>
  );
};
