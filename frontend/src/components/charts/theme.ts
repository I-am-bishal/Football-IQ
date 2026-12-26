import { useTheme } from "@/hooks/useTheme";

/** Theme-aware chart palettes and axis styling. */
export const SERIES_COLORS = ["#10b981", "#22d3ee", "#60a5fa", "#a78bfa"] as const;

export const GROUP_COLORS = {
  GK: "#fbbf24",
  DEF: "#60a5fa",
  MID: "#10b981",
  FWD: "#a78bfa",
} as const;

export function useChartTheme() {
  const { theme } = useTheme();
  const isLight = theme === "light";
  return {
    isLight,
    accent: isLight ? "#059669" : "#10b981",
    cyan: isLight ? "#0891b2" : "#22d3ee",
    grid: isLight ? "#dbe3ef" : "#1a2740",
    cursor: isLight ? "#94a3b8" : "#3a4b68",
    axisStroke: isLight ? "#64748b" : "#64748f",
    angleTick: isLight ? "#334155" : "#b0bed4",
    legendColor: isLight ? "#475569" : "#8495b2",
    axis: {
      stroke: isLight ? "#64748b" : "#7486a6",
      fontSize: 11,
      tickLine: false,
      axisLine: { stroke: isLight ? "#d4deeb" : "#1b2840" },
    },
    gridProps: {
      stroke: isLight ? "#e2e8f0" : "#1b2840",
      strokeDasharray: "3 4",
      vertical: false,
    },
  };
}

// Backwards-compatible defaults for any direct imports
export const AXIS = {
  stroke: "#7486a6",
  fontSize: 11,
  tickLine: false,
  axisLine: { stroke: "#1b2840" },
} as const;

export const GRID = { stroke: "#1b2840", strokeDasharray: "3 4", vertical: false } as const;
