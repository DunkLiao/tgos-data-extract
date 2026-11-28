import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { CHAPTERS, COLORS, FONT_SANS, chapterAccent } from "../theme";
import type { SubtitleCue } from "../generated/timeline";

interface StudioFrameProps {
  chapterIndex: number;
  sceneTitle: string;
  durationInFrames: number;
  cues: SubtitleCue[];
  children: React.ReactNode;
}

export const StudioFrame: React.FC<StudioFrameProps> = ({
  chapterIndex,
  sceneTitle,
  durationInFrames,
  cues,
  children,
}) => {
  const frame = useCurrentFrame();

  const fadeIn = interpolate(frame, [0, 10], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const fadeOut = interpolate(
    frame,
    [Math.max(0, durationInFrames - 8), durationInFrames],
    [1, 0],
    {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    }
  );
  const contentOpacity = Math.min(fadeIn, fadeOut);

  const activeCue = cues.find((c) => frame >= c.startFrame && frame <= c.endFrame);
  const accent = chapterAccent(chapterIndex);

  return (
    <AbsoluteFill
      style={{
        background: `linear-gradient(145deg, ${COLORS.bgDeep} 0%, ${COLORS.bgSurface} 55%, #0D172B 100%)`,
        fontFamily: FONT_SANS,
        color: COLORS.textMain,
        overflow: "hidden",
      }}
    >
      {/* Subtle coordinate grid background */}
      <svg
        width={1920}
        height={1080}
        style={{ position: "absolute", inset: 0, opacity: 0.14, pointerEvents: "none" }}
      >
        <defs>
          <pattern id="grid64" width="64" height="64" patternUnits="userSpaceOnUse">
            <path d="M 64 0 L 0 0 0 64" fill="none" stroke="#334155" strokeWidth="1" />
          </pattern>
        </defs>
        <rect width="1920" height="1080" fill="url(#grid64)" />
      </svg>

      {/* Top Header */}
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          right: 0,
          height: 68,
          padding: "0 48px",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          backgroundColor: "rgba(11, 18, 32, 0.92)",
          borderBottom: `1px solid ${COLORS.borderSubtle}`,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
          <div
            style={{
              width: 10,
              height: 28,
              borderRadius: 4,
              backgroundColor: accent,
            }}
          />
          <span style={{ fontSize: 21, fontWeight: 700, letterSpacing: 0.4 }}>
            TGOS 批次門牌自動化工具組
          </span>
          <span
            style={{
              fontSize: 16,
              color: COLORS.textMuted,
              paddingLeft: 12,
              borderLeft: `1px solid ${COLORS.borderSubtle}`,
            }}
          >
            {sceneTitle}
          </span>
        </div>

        {/* 6-step chapter progress bar */}
        <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
          {CHAPTERS.map((label, idx) => {
            const isActive = idx === chapterIndex;
            const isDone = idx < chapterIndex;
            const pillAccent = chapterAccent(idx);
            return (
              <div
                key={label}
                style={{
                  padding: "6px 13px",
                  borderRadius: 999,
                  fontSize: 15,
                  fontWeight: isActive ? 700 : 500,
                  backgroundColor: isActive
                    ? pillAccent
                    : isDone
                      ? "rgba(51, 65, 85, 0.55)"
                      : "rgba(30, 41, 59, 0.45)",
                  color: isActive ? "#FFFFFF" : isDone ? "#E2E8F0" : COLORS.textMuted,
                  border: `1px solid ${isActive ? pillAccent : "rgba(148, 163, 184, 0.18)"}`,
                }}
              >
                {label}
              </div>
            );
          })}
        </div>
      </div>

      {/* Safe Content Container */}
      <div
        style={{
          position: "absolute",
          top: 82,
          left: 64,
          right: 64,
          bottom: 132,
          opacity: contentOpacity,
          display: "flex",
          flexDirection: "column",
        }}
      >
        {children}
      </div>

      {/* Bottom Subtitle Bar */}
      <div
        style={{
          position: "absolute",
          bottom: 24,
          left: 100,
          right: 100,
          height: 86,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          pointerEvents: "none",
        }}
      >
        {activeCue ? (
          <div
            style={{
              backgroundColor: "rgba(8, 15, 29, 0.92)",
              border: "1px solid rgba(148, 163, 184, 0.34)",
              borderRadius: 14,
              padding: "14px 32px",
              boxShadow: "0 10px 28px rgba(0, 0, 0, 0.45)",
              maxWidth: 1640,
            }}
          >
            <span
              style={{
                fontSize: 30,
                fontWeight: 700,
                color: "#FFFFFF",
                letterSpacing: 0.4,
                lineHeight: 1.35,
              }}
            >
              {activeCue.text}
            </span>
          </div>
        ) : null}
      </div>
    </AbsoluteFill>
  );
};
