/** Chart palette and shared axis styling (dark surface, one accent). */
export const SERIES_COLORS = ["#10b981", "#60a5fa", "#fbbf24", "#a78bfa"] as const;

export const GROUP_COLORS = {
  GK: "#fbbf24",
  DEF: "#60a5fa",
  MID: "#10b981",
  FWD: "#a78bfa",
} as const;

export const AXIS = {
  stroke: "#64748f",
  fontSize: 11,
  tickLine: false,
  axisLine: { stroke: "#1a2740" },
} as const;

export const GRID = { stroke: "#1a2740", strokeDasharray: "3 3", vertical: false } as const;
