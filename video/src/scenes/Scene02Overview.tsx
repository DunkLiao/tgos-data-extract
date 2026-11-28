import React from "react";
import { Img, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { COLORS, FONT_MONO, FONT_SANS } from "../theme";

const NODES = [
  { label: "1. 準備門牌 CSV", sub: "欄位: id, Address", color: "#64748B" },
  { label: "2. 前端自動上傳", sub: "TGOS_Address_Uploader.exe", color: COLORS.frontendPrimary },
  { label: "3. TGOS 批次比對", sub: "完成後寄發通知信", color: COLORS.amber },
  { label: "4. 後端自動擷取", sub: "TGOS_Result_Extractor.exe", color: COLORS.backendPrimary },
  { label: "5. 報表與雙資料庫", sub: "CSV / JSON / SQLite / Access", color: "#38BDF8" },
];

export const Scene02Overview: React.FC<{ durationInFrames: number }> = ({ durationInFrames }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = frame / durationInFrames;

  const dashOffset = -(frame * 2.5);
  const cardsReveal = interpolate(p, [0.22, 0.38], [0, 1], {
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
        padding: "12px 6px",
        fontFamily: FONT_SANS,
      }}
    >
      {/* Pipeline Flow Strip */}
      <div
        style={{
          backgroundColor: COLORS.bgCard,
          border: `1px solid ${COLORS.borderSubtle}`,
          borderRadius: 18,
          padding: "26px 28px",
        }}
      >
        <div style={{ fontSize: 24, fontWeight: 800, marginBottom: 22, color: "#E2E8F0" }}>
          整體作業流程圖（兩大獨立模組串接）
        </div>

        <div style={{ position: "relative", display: "flex", alignItems: "center", justifyContent: "space-between" }}>
          {/* Animated dashed connector line behind nodes */}
          <svg
            width={1680}
            height={12}
            style={{ position: "absolute", top: 52, left: 40, pointerEvents: "none" }}
          >
            <line
              x1={0}
              y1={6}
              x2={1600}
              y2={6}
              stroke="#38BDF8"
              strokeWidth={4}
              strokeDasharray="12 10"
              strokeDashoffset={dashOffset}
              opacity={0.7}
            />
          </svg>

          {NODES.map((n, i) => {
            const s = spring({
              frame: Math.max(0, frame - i * 8),
              fps,
              config: { damping: 14, stiffness: 120 },
            });
            const isHighlighted =
              (i === 1 && p >= 0.12 && p < 0.52) || (i === 3 && p >= 0.52);

            return (
              <div
                key={n.label}
                style={{
                  width: 304,
                  backgroundColor: isHighlighted ? "#1E293B" : COLORS.bgSurface,
                  border: `2px solid ${isHighlighted ? n.color : `${n.color}77`}`,
                  borderRadius: 14,
                  padding: "18px 16px",
                  zIndex: 2,
                  boxShadow: isHighlighted ? `0 0 24px ${n.color}44` : "0 6px 16px rgba(0,0,0,0.3)",
                  transform: `scale(${(0.9 + 0.1 * s) * (isHighlighted ? 1.04 : 1)})`,
                }}
              >
                <div style={{ fontSize: 20, fontWeight: 800, color: n.color }}>{n.label}</div>
                <div style={{ fontSize: 15, color: "#CBD5E1", marginTop: 8, fontFamily: FONT_MONO }}>
                  {n.sub}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Two Module Deep-Dive Cards */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "1fr 1fr",
          gap: 28,
          flex: 1,
          marginTop: 24,
          opacity: cardsReveal,
        }}
      >
        {/* Frontend Card */}
        <div
          style={{
            backgroundColor: COLORS.bgCard,
            border: `2px solid ${p >= 0.12 && p < 0.54 ? COLORS.frontendPrimary : COLORS.borderSubtle}`,
            borderRadius: 18,
            padding: "26px 30px",
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 18 }}>
            <Img
              src={staticFile("assets/frontend_icon.png")}
              style={{ width: 76, height: 76, objectFit: "contain" }}
            />
            <div>
              <div style={{ fontSize: 15, color: COLORS.frontendPrimary, fontWeight: 700 }}>
                模組一｜前端自動上傳
              </div>
              <div style={{ fontSize: 26, fontWeight: 800, fontFamily: FONT_MONO, marginTop: 4 }}>
                TGOS_Address_Uploader.exe
              </div>
            </div>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 12, marginTop: 18 }}>
            {[
              "• 開啟本機正常 Chrome / Edge (CDP 9333)，Google 登入不被擋",
              "• 自動填入 TGOS_APIKEY、選取 EPSG:4326 (WGS84) 坐標",
              "• 掛載門牌 CSV，自動處理確認與結果彈窗",
              "• 自動儲存送出前 (pre_submit) 與結果 (result) 雙截圖",
            ].map((line) => (
              <div
                key={line}
                style={{
                  backgroundColor: "rgba(14, 165, 233, 0.1)",
                  borderRadius: 10,
                  padding: "11px 16px",
                  fontSize: 18,
                  color: "#E0F2FE",
                }}
              >
                {line}
              </div>
            ))}
          </div>
        </div>

        {/* Backend Card */}
        <div
          style={{
            backgroundColor: COLORS.bgCard,
            border: `2px solid ${p >= 0.54 ? COLORS.backendPrimary : COLORS.borderSubtle}`,
            borderRadius: 18,
            padding: "26px 30px",
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: 18 }}>
            <Img
              src={staticFile("assets/backend_icon.png")}
              style={{ width: 76, height: 76, objectFit: "contain" }}
            />
            <div>
              <div style={{ fontSize: 15, color: COLORS.backendPrimary, fontWeight: 700 }}>
                模組二｜後端收信與解析入庫
              </div>
              <div style={{ fontSize: 26, fontWeight: 800, fontFamily: FONT_MONO, marginTop: 4 }}>
                TGOS_Result_Extractor.exe
              </div>
            </div>
          </div>

          <div style={{ display: "flex", flexDirection: "column", gap: 12, marginTop: 18 }}>
            {[
              "• 支援 Gmail (IMAP) 與本機傳統版 Classic Outlook 雙來源",
              "• 自動搜尋通知信、擷取下載連結並備份原始 .eml / .msg",
              "• 解析比對狀態：matched（成功）/ multiple（多筆）/ not_found",
              "• 匯出標準化 CSV / JSON / 摘要，同步寫入 SQLite 與 Access",
            ].map((line) => (
              <div
                key={line}
                style={{
                  backgroundColor: "rgba(16, 185, 129, 0.1)",
                  borderRadius: 10,
                  padding: "11px 16px",
                  fontSize: 18,
                  color: "#D1FAE5",
                }}
              >
                {line}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
