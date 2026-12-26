import { useTheme } from "@/hooks/useTheme";

/** Theme-aware chart palettes — Electric Volt · Ice Cyan · Stadium Purple · Neon Mint. */
export const SERIES_COLORS = ["#C6FF3D", "#39D5E8", "#9B7BFF", "#43E6A0"] as const;

export const GROUP_COLORS = {
  GK: "#FFB84D",
  DEF: "#39D5E8",
  MID: "#C6FF3D",
  FWD: "#9B7BFF",
} as const;

export function useChartTheme() {
  const { theme } = useTheme();
  const isLight = theme === "light";
  return {
    isLight,
    accent: isLight ? "#65A30D" : "#C6FF3D",
    cyan: isLight ? "#0891B2" : "#39D5E8",
    purple: isLight ? "#6D4AFF" : "#9B7BFF",
    grid: isLight ? "#D7E0EC" : "#29364A",
    cursor: isLight ? "#8C9FB8" : "#4B5E7B",
    axisStroke: isLight ? "#64748B" : "#A3ADBD",
    angleTick: isLight ? "#29364A" : "#CFD6E2",
    legendColor: isLight ? "#4B5E7B" : "#A3ADBD",
    axis: {
      stroke: isLight ? "#64748B" : "#A3ADBD",
      fontSize: 11,
      tickLine: false,
      axisLine: { stroke: isLight ? "#CDD7E5" : "#29364A" },
    },
    gridProps: {
      stroke: isLight ? "#E2E8F2" : "#29364A",
      strokeDasharray: "3 4",
      vertical: false,
    },
  };
}

// Backwards-compatible defaults for any direct imports
export const AXIS = {
  stroke: "#A3ADBD",
  fontSize: 11,
  tickLine: false,
  axisLine: { stroke: "#29364A" },
} as const;

export const GRID = { stroke: "#29364A", strokeDasharray: "3 4", vertical: false } as const;
