import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { CalloutBanner } from "../components/CalloutBadge";
import { COLORS, FONT_MONO, FONT_SANS } from "../theme";

const ENV_CHECKS = [
  { title: "作業系統", detail: "Windows 10 / Windows 11 (64-bit)" },
  { title: "瀏覽器（前端必備）", detail: "已安裝 Google Chrome 或 Microsoft Edge" },
  { title: "TGOS 帳號與金鑰", detail: "已申請審核通過之「批次門牌地址比對 APIKEY」" },
];

const CSV_ROWS = [
  ["id", "Address", "Response_Address", "Response_X", "Response_Y"],
  ["1", "新北市中和區平河里1鄰連城路260號1樓", "", "", ""],
  ["2", "新北市三峽區龍埔里5鄰三樹路336號1樓", "", "", ""],
  ["3", "新北市新莊區中信里13鄰中和街204巷1號", "", "", ""],
];

export const Scene03PrepEnv: React.FC<{ durationInFrames: number }> = ({ durationInFrames }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = frame / durationInFrames;

  const csvReveal = interpolate(p, [0.35, 0.48], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div
      style={{
        flex: 1,
        display: "grid",
        gridTemplateColumns: "0.9fr 1.25fr",
        gap: 28,
        padding: "12px 6px",
        fontFamily: FONT_SANS,
      }}
    >
      {/* Left: Environment Checklist */}
      <div
        style={{
          backgroundColor: COLORS.bgCard,
          border: `1px solid ${COLORS.borderSubtle}`,
          borderRadius: 18,
          padding: "28px 28px",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
        }}
      >
        <div>
          <div style={{ fontSize: 26, fontWeight: 800, color: COLORS.frontendPrimary }}>
            事前準備 1｜系統與帳號環境
          </div>
          <div style={{ fontSize: 17, color: COLORS.textMuted, marginTop: 6 }}>
            免安裝 .exe 版不需安裝 Python，確認以下三項即可開工
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 16, marginTop: 24 }}>
            {ENV_CHECKS.map((item, idx) => {
              const s = spring({
                frame: Math.max(0, frame - (10 + idx * 14)),
                fps,
                config: { damping: 14, stiffness: 120 },
              });
              return (
                <div
                  key={item.title}
                  style={{
                    backgroundColor: COLORS.bgSurface,
                    border: `1.5px solid ${COLORS.frontendPrimary}55`,
                    borderRadius: 14,
                    padding: "18px 20px",
                    display: "flex",
                    alignItems: "center",
                    gap: 16,
                    transform: `translateX(${(1 - s) * -18}px)`,
                  }}
                >
                  <div
                    style={{
                      width: 36,
                      height: 36,
                      borderRadius: "50%",
                      backgroundColor: COLORS.backendPrimary,
                      color: "#FFFFFF",
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "center",
                      fontSize: 20,
                      fontWeight: 800,
                      flexShrink: 0,
                    }}
                  >
                    ✓
                  </div>
                  <div>
                    <div style={{ fontSize: 20, fontWeight: 700 }}>{item.title}</div>
                    <div style={{ fontSize: 17, color: "#CBD5E1", marginTop: 4 }}>{item.detail}</div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        <CalloutBanner
          variant="info"
          enterFrame={Math.round(durationInFrames * 0.7)}
          title="快捷預選小技巧"
          subtitle="將門牌檔命名為 Address_100.csv 放在前端同層目錄，開啟程式時會自動預選！"
        />
      </div>

      {/* Right: CSV Format Preview */}
      <div
        style={{
          backgroundColor: COLORS.bgCard,
          border: `1px solid ${COLORS.borderSubtle}`,
          borderRadius: 18,
          padding: "28px 28px",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          opacity: csvReveal,
        }}
      >
        <div>
          <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
            <div style={{ fontSize: 26, fontWeight: 800, color: "#38BDF8" }}>
              事前準備 2｜門牌輸入 CSV 格式規範
            </div>
            <div style={{ display: "flex", gap: 10 }}>
              <span
                style={{
                  backgroundColor: "rgba(16, 185, 129, 0.16)",
                  border: `1px solid ${COLORS.backendPrimary}`,
                  color: "#6EE7B7",
                  borderRadius: 8,
                  padding: "4px 12px",
                  fontSize: 15,
                  fontWeight: 700,
                }}
              >
                建議 UTF-8 編碼
              </span>
              <span
                style={{
                  backgroundColor: COLORS.amberBg,
                  border: `1px solid ${COLORS.amber}`,
                  color: "#FDE68A",
                  borderRadius: 8,
                  padding: "4px 12px",
                  fontSize: 15,
                  fontWeight: 700,
                }}
              >
                每日上限 10,000 筆
              </span>
            </div>
          </div>

          <div style={{ fontSize: 17, color: COLORS.textMuted, marginTop: 8 }}>
            標題列必備 <code style={{ color: "#38BDF8", fontFamily: FONT_MONO }}>id</code> 與{" "}
            <code style={{ color: "#38BDF8", fontFamily: FONT_MONO }}>Address</code> 兩欄，可附帶空白的回傳欄位
          </div>

          {/* CSV Table */}
          <div
            style={{
              marginTop: 22,
              backgroundColor: "#0F172A",
              border: "1px solid #334155",
              borderRadius: 12,
              overflow: "hidden",
              fontFamily: FONT_MONO,
            }}
          >
            {CSV_ROWS.map((row, rIdx) => (
              <div
                key={rIdx}
                style={{
                  display: "grid",
                  gridTemplateColumns: "70px 1.8fr 1fr 0.7fr 0.7fr",
                  backgroundColor: rIdx === 0 ? "#1E293B" : rIdx % 2 === 1 ? "#0F172A" : "#131D31",
                  borderBottom: "1px solid #1E293B",
                  padding: "13px 16px",
                  fontSize: rIdx === 0 ? 15 : 15,
                  fontWeight: rIdx === 0 ? 800 : 400,
                  color: rIdx === 0 ? "#38BDF8" : "#E2E8F0",
                }}
              >
                {row.map((cell, cIdx) => {
                  const isRequiredCol = rIdx === 0 && (cIdx === 0 || cIdx === 1);
                  return (
                    <div
                      key={cIdx}
                      style={{
                        color: isRequiredCol ? "#FDE047" : undefined,
                        whiteSpace: "nowrap",
                        overflow: "hidden",
                        textOverflow: "ellipsis",
                        paddingRight: 8,
                      }}
                    >
                      {cell || (rIdx > 0 ? "（留空）" : "")}
                    </div>
                  );
                })}
              </div>
            ))}
          </div>
        </div>

        {/* Raw CSV Snippet */}
        <div
          style={{
            backgroundColor: "#090F1C",
            border: "1px solid #334155",
            borderRadius: 12,
            padding: "16px 20px",
            fontFamily: FONT_MONO,
            fontSize: 15,
            color: "#94A3B8",
            lineHeight: 1.65,
          }}
        >
          <div style={{ color: "#38BDF8", fontWeight: 700, marginBottom: 4 }}>純文字格式範例：</div>
          <div>id,Address,Response_Address,Response_X,Response_Y</div>
          <div>1,新北市中和區平河里1鄰連城路260號1樓,,,</div>
          <div>2,新北市三峽區龍埔里5鄰三樹路336號1樓,,,</div>
        </div>
      </div>
    </div>
  );
};
