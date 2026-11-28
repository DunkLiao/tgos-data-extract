export const COLORS = {
  bgDeep: "#0B1220",
  bgSurface: "#111C33",
  bgCard: "#16233B",
  bgCardLight: "#1E2D4A",
  frontendPrimary: "#0EA5E9",
  frontendDark: "#0B4F8A",
  frontendGlow: "rgba(14, 165, 233, 0.22)",
  backendPrimary: "#10B981",
  backendDark: "#046C4E",
  backendGlow: "rgba(16, 185, 129, 0.22)",
  amber: "#F59E0B",
  amberBg: "rgba(245, 158, 11, 0.14)",
  red: "#EF4444",
  redBg: "rgba(239, 68, 68, 0.14)",
  green: "#22C55E",
  textMain: "#F8FAFC",
  textMuted: "#94A3B8",
  borderSubtle: "rgba(148, 163, 184, 0.22)",
  winBg: "#F3F4F6",
  winCard: "#FFFFFF",
  winBorder: "#CBD5E1",
  winText: "#1E293B",
  winMuted: "#64748B",
} as const;

export const FONT_SANS = '"Noto Sans TC", "Microsoft JhengHei UI", "Segoe UI", sans-serif';
export const FONT_MONO = '"Consolas", "Courier New", monospace';

export const CHAPTERS = [
  "1. 流程總覽",
  "2. 事前準備",
  "3. 前端上傳",
  "4. 後端解析",
  "5. 救援排錯",
  "6. 結語資源",
] as const;

export function chapterAccent(chapterIndex: number): string {
  if (chapterIndex === 2) return COLORS.frontendPrimary;
  if (chapterIndex === 3) return COLORS.backendPrimary;
  if (chapterIndex === 4) return COLORS.amber;
  return COLORS.frontendPrimary;
}
