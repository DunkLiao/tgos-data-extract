import React from "react";
import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { CalloutBanner } from "../components/CalloutBadge";
import { COLORS, FONT_MONO, FONT_SANS } from "../theme";

export const Scene04PrepMail: React.FC<{ durationInFrames: number }> = ({ durationInFrames }) => {
  const frame = useCurrentFrame();
  const p = frame / durationInFrames;

  const outlookIn = interpolate(p, [0.42, 0.55], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const accessIn = interpolate(p, [0.74, 0.86], [0, 1], {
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
        padding: "10px 6px",
        fontFamily: FONT_SANS,
      }}
    >
      {/* Two-Column Mail Source Comparison */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 28, flex: 1 }}>
        {/* Gmail IMAP */}
        <div
          style={{
            backgroundColor: COLORS.bgCard,
            border: `2px solid ${p < 0.45 ? COLORS.frontendPrimary : COLORS.borderSubtle}`,
            borderRadius: 18,
            padding: "24px 28px",
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
          }}
        >
          <div>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
              <span style={{ fontSize: 26, fontWeight: 800, color: "#38BDF8" }}>
                選項 A｜Gmail (IMAP)
              </span>
              <span
                style={{
                  backgroundColor: "rgba(14, 165, 233, 0.16)",
                  color: "#7DD3FC",
                  padding: "4px 12px",
                  borderRadius: 8,
                  fontSize: 15,
                  fontWeight: 700,
                }}
              >
                適用個人 / 雲端信箱
              </span>
            </div>

            <div style={{ display: "flex", flexDirection: "column", gap: 14, marginTop: 22 }}>
              {[
                "1. 登入 Google 帳號 → 安全性 → 開啟「兩步驟驗證」",
                "2. 搜尋「應用程式密碼」→ 建立一組 16 碼專用密碼",
                "3. 進入 Gmail 設定 → 轉寄和 POP/IMAP → 確認「啟用 IMAP」",
              ].map((step) => (
                <div
                  key={step}
                  style={{
                    backgroundColor: COLORS.bgSurface,
                    borderRadius: 12,
                    padding: "14px 18px",
                    fontSize: 19,
                    color: "#F1F5F9",
                    borderLeft: `4px solid ${COLORS.frontendPrimary}`,
                  }}
                >
                  {step}
                </div>
              ))}
            </div>
          </div>

          <CalloutBanner
            variant="danger"
            enterFrame={24}
            title="禁止填寫一般 Google 登入密碼！"
            subtitle="必須使用 16 碼「應用程式密碼」（如 abcd efgh ijkl mnop），否則 IMAP 驗證會失敗。"
          />
        </div>

        {/* Classic Outlook */}
        <div
          style={{
            backgroundColor: COLORS.bgCard,
            border: `2px solid ${p >= 0.45 && p < 0.8 ? COLORS.backendPrimary : COLORS.borderSubtle}`,
            borderRadius: 18,
            padding: "24px 28px",
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
            opacity: outlookIn,
          }}
        >
          <div>
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
              <span style={{ fontSize: 26, fontWeight: 800, color: COLORS.backendPrimary }}>
                選項 B｜本機 Outlook (Classic)
              </span>
              <span
                style={{
                  backgroundColor: "rgba(16, 185, 129, 0.16)",
                  color: "#6EE7B7",
                  padding: "4px 12px",
                  borderRadius: 8,
                  fontSize: 15,
                  fontWeight: 700,
                }}
              >
                免填帳號密碼
              </span>
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 14, marginTop: 22 }}>
              <div
                style={{
                  backgroundColor: "rgba(16, 185, 129, 0.14)",
                  border: `2px solid ${COLORS.backendPrimary}`,
                  borderRadius: 12,
                  padding: "18px 16px",
                  textAlign: "center",
                }}
              >
                <div style={{ fontSize: 24, fontWeight: 800, color: "#6EE7B7" }}>✓ 支援</div>
                <div style={{ fontSize: 19, fontWeight: 700, marginTop: 8 }}>
                  傳統版 Outlook (classic)
                </div>
                <div style={{ fontSize: 15, color: "#A7F3D0", marginTop: 4 }}>
                  支援本機 COM 自動化與 .msg 備份
                </div>
              </div>

              <div
                style={{
                  backgroundColor: "rgba(239, 68, 68, 0.14)",
                  border: `2px solid ${COLORS.red}`,
                  borderRadius: 12,
                  padding: "18px 16px",
                  textAlign: "center",
                }}
              >
                <div style={{ fontSize: 24, fontWeight: 800, color: "#FCA5A5" }}>✕ 不支援</div>
                <div style={{ fontSize: 19, fontWeight: 700, marginTop: 8 }}>
                  新版 New Outlook
                </div>
                <div style={{ fontSize: 15, color: "#FECACA", marginTop: 4 }}>
                  無本機 COM 介面，無法直接擷取
                </div>
              </div>
            </div>
          </div>

          <CalloutBanner
            variant="warning"
            enterFrame={Math.round(durationInFrames * 0.56)}
            title="權限層級必須一致"
            subtitle="本工具與 Outlook 皆以一般使用者權限開啟，切勿一邊以「系統管理員身分」執行。"
          />
        </div>
      </div>

      {/* Bottom Access Driver Strip */}
      <div
        style={{
          marginTop: 20,
          backgroundColor: COLORS.bgCard,
          border: `1px solid ${COLORS.borderSubtle}`,
          borderRadius: 14,
          padding: "16px 26px",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          opacity: accessIn,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
          <span
            style={{
              backgroundColor: "rgba(148, 163, 184, 0.2)",
              color: "#E2E8F0",
              padding: "4px 12px",
              borderRadius: 8,
              fontSize: 15,
              fontWeight: 700,
            }}
          >
            選用環境
          </span>
          <span style={{ fontSize: 20, fontWeight: 700 }}>
            Microsoft Access 資料庫 (.accdb)
          </span>
          <span style={{ fontSize: 17, color: COLORS.textMuted }}>
            — 需安裝 64-bit Access Database Engine 驅動
          </span>
        </div>

        <div
          style={{
            fontSize: 17,
            color: "#A7F3D0",
            fontFamily: FONT_MONO,
            backgroundColor: "rgba(16, 185, 129, 0.14)",
            padding: "6px 14px",
            borderRadius: 8,
          }}
        >
          僅用 SQLite/CSV → 可設定 ACCESS_ENABLED=false
        </div>
      </div>
    </div>
  );
};
