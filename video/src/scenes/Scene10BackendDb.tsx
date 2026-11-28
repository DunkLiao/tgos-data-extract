import React from "react";
import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { AnimatedCursor } from "../components/AnimatedCursor";
import { AppWindow, LabelFrame } from "../components/AppWindow";
import { COLORS, FONT_MONO, FONT_SANS } from "../theme";

export const Scene10BackendDb: React.FC<{ durationInFrames: number }> = ({ durationInFrames }) => {
  const frame = useCurrentFrame();
  const p = frame / durationInFrames;
  const f = (frac: number) => Math.round(durationInFrames * frac);

  const showAccess = p >= 0.22 && p < 0.34;
  const filteredMultiple = p >= 0.36;
  const detailPopup = p >= 0.48 && p < 0.72;
  const showDataFolder = p >= 0.72;

  const dataReveal = interpolate(p, [0.72, 0.80], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const waypoints = [
    { frame: 0, x: 400, y: 200 },
    { frame: f(0.20), x: 165, y: 155, click: true }, // Access radio
    { frame: f(0.34), x: 160, y: 382, click: true }, // Filter multiple
    { frame: f(0.46), x: 350, y: 468, click: true }, // Double-click multiple row
  ];

  const tabs = ["信件同步與輪詢", "本機 CSV 解析與資料庫同步", "資料庫檢視", "環境設定 (.env)"];

  return (
    <div style={{ flex: 1, display: "flex", gap: 24, padding: "10px 6px", fontFamily: FONT_SANS, position: "relative" }}>
      {!showDataFolder ? (
        <div style={{ flex: 1, position: "relative" }}>
          <AppWindow title="TGOS 回覆信件自動擷取與解析工具" iconFile="assets/backend_icon.png">
            {/* Tabs */}
            <div style={{ display: "flex", gap: 4, borderBottom: "2px solid #CBD5E1", marginBottom: 10 }}>
              {tabs.map((t, idx) => {
                const active = idx === 2;
                return (
                  <div
                    key={t}
                    style={{
                      padding: "7px 14px",
                      fontSize: 13.5,
                      fontWeight: active ? 700 : 500,
                      backgroundColor: active ? "#FFFFFF" : "#E2E8F0",
                      color: active ? COLORS.backendDark : "#475569",
                      borderTopLeftRadius: 6,
                      borderTopRightRadius: 6,
                      border: active ? "1px solid #CBD5E1" : "1px solid transparent",
                      borderBottom: active ? "2px solid #FFFFFF" : "none",
                      marginBottom: -2,
                    }}
                  >
                    {t}
                  </div>
                );
              })}
            </div>

            {/* DB Selector Bar */}
            <div style={{ display: "flex", alignItems: "center", gap: 18, marginBottom: 10, fontSize: 14 }}>
              <span style={{ fontWeight: 700, color: showAccess ? "#64748B" : COLORS.backendDark }}>
                {showAccess ? "○" : "●"} SQLite
              </span>
              <span style={{ fontWeight: 700, color: showAccess ? COLORS.backendDark : "#64748B" }}>
                {showAccess ? "●" : "○"} Access
              </span>
              <div style={{ backgroundColor: "#E2E8F0", border: "1px solid #94A3B8", borderRadius: 5, padding: "4px 12px", fontSize: 13 }}>
                重新整理
              </div>
              <span style={{ color: "#475569" }}>共 2 批次 ｜ 100 筆地址明細</span>
            </div>

            {/* email_runs */}
            <LabelFrame title=" 批次 (email_runs) " style={{ marginBottom: 10 }}>
              <div style={{ fontFamily: FONT_MONO, fontSize: 13, border: "1px solid #CBD5E1", borderRadius: 6, overflow: "hidden" }}>
                <div style={{ display: "grid", gridTemplateColumns: "50px 100px 80px 70px 70px 80px 180px 1fr", backgroundColor: "#E2E8F0", padding: "7px 10px", fontWeight: 700 }}>
                  <span>id</span><span>狀態</span><span>總筆數</span><span>成功</span><span>多筆</span><span>找不到</span><span>處理時間</span><span>job_id</span>
                </div>
                <div style={{ display: "grid", gridTemplateColumns: "50px 100px 80px 70px 70px 80px 180px 1fr", backgroundColor: "#DBEAFE", padding: "8px 10px", fontWeight: 600 }}>
                  <span>1</span><span style={{ color: "#15803D" }}>completed</span><span>100</span><span>92</span><span>6</span><span>2</span><span>2026-11-28 20:52</span><span>tgos_job_20261128_01</span>
                </div>
              </div>
            </LabelFrame>

            {/* Filter Bar */}
            <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 10, fontSize: 13.5 }}>
              <span>狀態</span>
              <div style={{ backgroundColor: "#FFFFFF", border: "1px solid #94A3B8", borderRadius: 5, padding: "4px 12px", fontWeight: 700, color: filteredMultiple ? "#B45309" : "#0F172A" }}>
                {filteredMultiple ? "multiple ▼" : "全部 ▼"}
              </div>
              <span>關鍵字</span>
              <div style={{ width: 220, backgroundColor: "#FFFFFF", border: "1px solid #94A3B8", borderRadius: 5, padding: "4px 10px", color: "#94A3B8" }}>
                輸入門牌關鍵字...
              </div>
              <div style={{ backgroundColor: "#E2E8F0", border: "1px solid #94A3B8", borderRadius: 5, padding: "4px 12px" }}>篩選</div>
              <span style={{ color: "#0369A1", fontWeight: 700 }}>（雙擊明細列可查看所有候選座標）</span>
            </div>

            {/* address_results */}
            <LabelFrame title=" 地址明細 (address_results) " style={{ flex: 1 }}>
              <div style={{ fontFamily: FONT_MONO, fontSize: 13, border: "1px solid #CBD5E1", borderRadius: 6, overflow: "hidden" }}>
                <div style={{ display: "grid", gridTemplateColumns: "55px 95px 75px 1.2fr 1.2fr 105px 105px", backgroundColor: "#E2E8F0", padding: "7px 10px", fontWeight: 700 }}>
                  <span>id</span><span>狀態</span><span>候選數</span><span>輸入地址</span><span>比對結果(主)</span><span>X</span><span>Y</span>
                </div>
                <div style={{ display: "grid", gridTemplateColumns: "55px 95px 75px 1.2fr 1.2fr 105px 105px", backgroundColor: "#FEF3C7", padding: "9px 10px", fontWeight: 700 }}>
                  <span>12</span><span style={{ color: "#B45309" }}>multiple</span><span>2</span><span>新北市中和區連城路260號</span><span>新北市中和區平河里連城路260號1樓</span><span>121.4871</span><span>24.9985</span>
                </div>
                {!filteredMultiple && (
                  <>
                    <div style={{ display: "grid", gridTemplateColumns: "55px 95px 75px 1.2fr 1.2fr 105px 105px", backgroundColor: "#FFFFFF", padding: "9px 10px" }}>
                      <span>1</span><span style={{ color: "#15803D" }}>matched</span><span>1</span><span>新北市三峽區三樹路336號1樓</span><span>新北市三峽區龍埔里三樹路336號1樓</span><span>121.3802</span><span>24.9371</span>
                    </div>
                    <div style={{ display: "grid", gridTemplateColumns: "55px 95px 75px 1.2fr 1.2fr 105px 105px", backgroundColor: "#F8FAFC", padding: "9px 10px" }}>
                      <span>45</span><span style={{ color: "#B91C1C" }}>not_found</span><span>0</span><span>新北市新莊區測試路999號</span><span>（無）</span><span>-</span><span>-</span>
                    </div>
                  </>
                )}
              </div>
            </LabelFrame>
          </AppWindow>

          {/* Candidate Detail Popup */}
          {detailPopup && (
            <div
              style={{
                position: "absolute",
                left: 340,
                top: 190,
                width: 880,
                backgroundColor: "#FFFFFF",
                border: `2px solid ${COLORS.frontendPrimary}`,
                borderRadius: 12,
                boxShadow: "0 22px 48px rgba(0,0,0,0.5)",
                overflow: "hidden",
                zIndex: 30,
              }}
            >
              <div style={{ backgroundColor: "#0F172A", color: "#FFFFFF", padding: "10px 16px", fontSize: 15, fontWeight: 700 }}>
                候選座標明細 — 第 12 筆（共 2 筆候選結果）
              </div>
              <div style={{ padding: 16, fontFamily: FONT_MONO, fontSize: 14, color: "#0F172A" }}>
                <div style={{ marginBottom: 10, fontFamily: FONT_SANS, fontWeight: 700, color: "#0369A1" }}>
                  ✓ 主座標欄位預設寫入第 1 筆，其餘候選完整保留於 JSON 與 address_candidates 資料表：
                </div>
                <div style={{ backgroundColor: "#ECFDF5", padding: "10px 12px", borderRadius: 6, marginBottom: 8 }}>
                  #1（主座標）｜ 新北市中和區平河里1鄰連城路260號1樓 ｜ X: 121.48712 ｜ Y: 24.99854
                </div>
                <div style={{ backgroundColor: "#F8FAFC", padding: "10px 12px", borderRadius: 6, border: "1px solid #CBD5E1" }}>
                  #2（候選二）｜ 新北市中和區平河里1鄰連城路260號2樓 ｜ X: 121.48715 ｜ Y: 24.99856
                </div>
              </div>
            </div>
          )}

          <AnimatedCursor waypoints={waypoints} />
        </div>
      ) : (
        /* data/ folder tree + 3 status legend */
        <div
          style={{
            flex: 1,
            display: "grid",
            gridTemplateColumns: "1.2fr 0.8fr",
            gap: 28,
            opacity: dataReveal,
          }}
        >
          <div
            style={{
              backgroundColor: COLORS.bgCard,
              border: `1px solid ${COLORS.borderSubtle}`,
              borderRadius: 18,
              padding: "26px 30px",
            }}
          >
            <div style={{ fontSize: 26, fontWeight: 800, color: COLORS.backendPrimary, marginBottom: 18 }}>
              📁 data/ 自動分類產出總覽
            </div>
            <div style={{ display: "flex", flexDirection: "column", gap: 12, fontFamily: FONT_MONO, fontSize: 17 }}>
              {[
                ["data/emails/", "原始信件備份（Gmail 為 .eml，Outlook 為 .msg）"],
                ["data/downloads/", "從通知信連結下載的原始 TGOS 成果 CSV"],
                ["data/parsed/*_parsed.csv", "標準化 10 欄報表 (UTF-8 with BOM)"],
                ["data/parsed/*_parsed.json", "含完整候選座標清單的結構化 JSON"],
                ["data/parsed/*_summary.json", "統計摘要與 not_found / multiple 明細"],
                ["data/tgos_results.db", "SQLite 關聯式資料庫"],
                ["data/tgos_results.accdb", "Microsoft Access 資料庫（自動建立）"],
              ].map(([path, desc]) => (
                <div
                  key={path}
                  style={{
                    backgroundColor: COLORS.bgSurface,
                    borderRadius: 10,
                    padding: "11px 16px",
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    borderLeft: `4px solid ${COLORS.backendPrimary}`,
                  }}
                >
                  <span style={{ color: "#6EE7B7", fontWeight: 700 }}>{path}</span>
                  <span style={{ fontFamily: FONT_SANS, fontSize: 16, color: "#E2E8F0" }}>{desc}</span>
                </div>
              ))}
            </div>
          </div>

          <div
            style={{
              backgroundColor: COLORS.bgCard,
              border: `1px solid ${COLORS.borderSubtle}`,
              borderRadius: 18,
              padding: "26px 28px",
              display: "flex",
              flexDirection: "column",
              justifyContent: "space-between",
            }}
          >
            <div style={{ fontSize: 24, fontWeight: 800, color: "#E2E8F0" }}>三種比對狀態說明</div>
            {[
              { code: "matched", title: "單筆成功", desc: "精準對應唯一門牌座標，match_count = 1。", color: COLORS.backendPrimary },
              { code: "multiple", title: "多筆候選", desc: "預設取第 1 筆寫入主座標，完整候選皆保留於資料庫與 JSON。", color: COLORS.amber },
              { code: "not_found", title: "查無門牌", desc: "TGOS 找不到對應地址（match_count = 0），方便後續人工檢核。", color: COLORS.red },
            ].map((s) => (
              <div
                key={s.code}
                style={{
                  backgroundColor: COLORS.bgSurface,
                  border: `1.5px solid ${s.color}77`,
                  borderRadius: 14,
                  padding: "18px 20px",
                }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                  <span style={{ fontFamily: FONT_MONO, fontSize: 18, fontWeight: 800, color: s.color }}>{s.code}</span>
                  <span style={{ fontSize: 20, fontWeight: 700 }}>｜ {s.title}</span>
                </div>
                <div style={{ fontSize: 17, color: "#CBD5E1", marginTop: 8, lineHeight: 1.45 }}>{s.desc}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
