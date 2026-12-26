import type { ReactNode } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from "recharts";
import { formatEur, formatMonth } from "@/lib/format";
import type { PositionGroup } from "@/types";
import { GROUP_COLORS, SERIES_COLORS, useChartTheme } from "./theme";

/** Frosted-glass tooltip shared by every chart. */
function TooltipShell({ title, children }: { title?: ReactNode; children: ReactNode }) {
  return (
    <div className="glass-strong rounded-xl px-3.5 py-2.5 text-xs">
      {title && <p className="mb-1 font-display font-semibold text-mist-100">{title}</p>}
      <div className="space-y-0.5 text-mist-300">{children}</div>
    </div>
  );
}

// ---------- value over time ----------
export interface TimePoint {
  date: string;
  value: number;
}

export function ValueAreaChart({ data, height = 260, name = "Value" }: { data: TimePoint[]; height?: number; name?: string }) {
  const t = useChartTheme();
  return (
    <div style={{ height }} role="img" aria-label={`${name} over time`}>
      <ResponsiveContainer>
        <AreaChart data={data} margin={{ top: 10, right: 10, bottom: 0, left: 0 }}>
          <defs>
            <linearGradient id="fiqAreaFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={t.accent} stopOpacity={0.34} />
              <stop offset="55%" stopColor={t.cyan} stopOpacity={0.1} />
              <stop offset="100%" stopColor={t.accent} stopOpacity={0} />
            </linearGradient>
            <linearGradient id="fiqAreaStroke" x1="0" y1="0" x2="1" y2="0">
              <stop offset="0%" stopColor={t.accent} />
              <stop offset="100%" stopColor={t.cyan} />
            </linearGradient>
          </defs>
          <CartesianGrid {...t.gridProps} />
          <XAxis dataKey="date" tickFormatter={formatMonth} {...t.axis} minTickGap={32} />
          <YAxis tickFormatter={(v: number) => formatEur(v)} width={58} {...t.axis} />
          <Tooltip
            cursor={{ stroke: t.cursor, strokeDasharray: "4 4" }}
            content={({ active, payload }) => {
              if (!active || !payload?.length) return null;
              const p = payload[0].payload as TimePoint;
              return (
                <TooltipShell title={new Date(p.date).toLocaleDateString("en-GB", { month: "long", year: "numeric" })}>
                  <p>
                    {name}: <span className="tabular font-mono font-semibold text-mist-100">{formatEur(p.value, false)}</span>
                  </p>
                </TooltipShell>
              );
            }}
          />
          <Area
            type="monotone"
            dataKey="value"
            stroke="url(#fiqAreaStroke)"
            strokeWidth={2.4}
            fill="url(#fiqAreaFill)"
            dot={{ r: 2, fill: t.accent, strokeWidth: 0 }}
            activeDot={{ r: 5, fill: t.cyan, stroke: t.accent, strokeWidth: 2 }}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

// ---------- vertical bars (distribution) ----------
export function CountBarChart({ data, height = 240 }: { data: { label: string; count: number }[]; height?: number }) {
  const t = useChartTheme();
  return (
    <div style={{ height }} role="img" aria-label="Number of players per market value bracket">
      <ResponsiveContainer>
        <BarChart data={data} margin={{ top: 10, right: 10, bottom: 0, left: -12 }}>
          <defs>
            <linearGradient id="fiqBarV" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={t.cyan} stopOpacity={0.95} />
              <stop offset="100%" stopColor={t.accent} stopOpacity={0.68} />
            </linearGradient>
          </defs>
          <CartesianGrid {...t.gridProps} />
          <XAxis dataKey="label" {...t.axis} interval={0} />
          <YAxis allowDecimals={false} {...t.axis} />
          <Tooltip
            cursor={{ fill: t.isLight ? "rgba(15,23,42,0.04)" : "rgba(255,255,255,0.04)" }}
            content={({ active, payload }) => {
              if (!active || !payload?.length) return null;
              const p = payload[0].payload as { label: string; count: number };
              return (
                <TooltipShell title={p.label}>
                  <p>
                    Players: <span className="tabular font-mono font-semibold text-mist-100">{p.count.toLocaleString("en-GB")}</span>
                  </p>
                </TooltipShell>
              );
            }}
          />
          <Bar dataKey="count" fill="url(#fiqBarV)" radius={[6, 6, 0, 0]} maxBarSize={46} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

// ---------- horizontal bars (league / position) ----------
export function HorizontalBarChart({
  data,
  height = 240,
  valueLabel,
}: {
  data: { label: string; value: number; sub?: string }[];
  height?: number;
  valueLabel: string;
}) {
  const t = useChartTheme();
  return (
    <div style={{ height }} role="img" aria-label={valueLabel}>
      <ResponsiveContainer>
        <BarChart data={data} layout="vertical" margin={{ top: 4, right: 16, bottom: 0, left: 8 }}>
          <defs>
            <linearGradient id="fiqBarH" x1="0" y1="0" x2="1" y2="0">
              <stop offset="0%" stopColor={t.accent} stopOpacity={0.72} />
              <stop offset="100%" stopColor={t.cyan} stopOpacity={0.95} />
            </linearGradient>
          </defs>
          <CartesianGrid {...t.gridProps} horizontal={false} vertical />
          <XAxis type="number" tickFormatter={(v: number) => formatEur(v)} {...t.axis} />
          <YAxis type="category" dataKey="label" width={116} {...t.axis} />
          <Tooltip
            cursor={{ fill: t.isLight ? "rgba(15,23,42,0.04)" : "rgba(255,255,255,0.04)" }}
            content={({ active, payload }) => {
              if (!active || !payload?.length) return null;
              const p = payload[0].payload as { label: string; value: number; sub?: string };
              return (
                <TooltipShell title={p.label}>
                  <p>
                    {valueLabel}: <span className="tabular font-mono font-semibold text-mist-100">{formatEur(p.value)}</span>
                  </p>
                  {p.sub && <p className="text-mist-400">{p.sub}</p>}
                </TooltipShell>
              );
            }}
          />
          <Bar dataKey="value" fill="url(#fiqBarH)" radius={[0, 6, 6, 0]} maxBarSize={22} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

// ---------- age vs value scatter ----------
interface AgePoint {
  id: number;
  name: string;
  age: number;
  value: number;
  group: PositionGroup;
}

const GROUP_ORDER: PositionGroup[] = ["GK", "DEF", "MID", "FWD"];
const GROUP_NAMES: Record<PositionGroup, string> = { GK: "Goalkeepers", DEF: "Defenders", MID: "Midfielders", FWD: "Forwards" };

export function AgeValueScatter({ data, height = 280 }: { data: AgePoint[]; height?: number }) {
  const t = useChartTheme();
  return (
    <div style={{ height }} role="img" aria-label="Scatter plot of player age against market value, log scale">
      <ResponsiveContainer>
        <ScatterChart margin={{ top: 8, right: 12, bottom: 4, left: 0 }}>
          <CartesianGrid stroke={t.grid} strokeDasharray="3 4" />
          <XAxis type="number" dataKey="age" name="Age" domain={[16, 38]} {...t.axis} />
          <YAxis
            type="number"
            dataKey="value"
            name="Value"
            scale="log"
            domain={[50_000, "auto"]}
            allowDataOverflow
            tickFormatter={(v: number) => formatEur(v)}
            width={58}
            {...t.axis}
          />
          <ZAxis range={[28, 28]} />
          <Legend iconType="circle" wrapperStyle={{ fontSize: 11, color: t.legendColor }} />
          <Tooltip
            cursor={{ strokeDasharray: "3 3", stroke: t.cursor }}
            content={({ active, payload }) => {
              if (!active || !payload?.length) return null;
              const p = payload[0].payload as AgePoint;
              return (
                <TooltipShell title={p.name}>
                  <p>Age {p.age}</p>
                  <p>
                    Recorded value: <span className="tabular font-mono font-semibold text-mist-100">{formatEur(p.value)}</span>
                  </p>
                </TooltipShell>
              );
            }}
          />
          {GROUP_ORDER.map((g) => (
            <Scatter
              key={g}
              name={GROUP_NAMES[g]}
              data={data.filter((d) => d.group === g)}
              fill={GROUP_COLORS[g]}
              fillOpacity={0.7}
              isAnimationActive={false}
            />
          ))}
        </ScatterChart>
      </ResponsiveContainer>
    </div>
  );
}

// ---------- radar ----------
export interface RadarSeries {
  name: string;
  values: Record<string, number | null>;
}

export function RadarCompare({
  metrics,
  series,
  height = 340,
}: {
  metrics: { key: string; label: string }[];
  series: RadarSeries[];
  height?: number;
}) {
  const t = useChartTheme();
  const data = metrics.map((m) => {
    const row: Record<string, string | number> = { metric: m.label };
    series.forEach((s, i) => {
      row[`s${i}`] = s.values[m.key] ?? 0;
    });
    return row;
  });
  return (
    <div style={{ height }} role="img" aria-label={`Radar chart of ${series.map((s) => s.name).join(", ")}`}>
      <ResponsiveContainer>
        <RadarChart data={data} outerRadius="72%">
          <PolarGrid stroke={t.grid} />
          <PolarAngleAxis dataKey="metric" tick={{ fill: t.angleTick, fontSize: 11 }} />
          <PolarRadiusAxis domain={[0, 100]} tick={false} axisLine={false} />
          {series.map((s, i) => (
            <Radar
              key={s.name}
              name={s.name}
              dataKey={`s${i}`}
              stroke={SERIES_COLORS[i % SERIES_COLORS.length]}
              fill={SERIES_COLORS[i % SERIES_COLORS.length]}
              fillOpacity={series.length === 1 ? 0.28 : 0.14}
              strokeWidth={2.2}
            />
          ))}
          {series.length > 1 && <Legend iconType="circle" wrapperStyle={{ fontSize: 11, color: t.angleTick }} />}
          <Tooltip
            content={({ active, payload, label }) => {
              if (!active || !payload?.length) return null;
              return (
                <TooltipShell title={String(label)}>
                  {payload.map((p) => (
                    <p key={String(p.name)} style={{ color: p.color }}>
                      {p.name}: <span className="tabular font-mono font-semibold">{Math.round(Number(p.value))}th pct</span>
                    </p>
                  ))}
                </TooltipShell>
              );
            }}
          />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  );
}

// ---------- grouped bars (per-90 comparison) ----------
export function GroupedBarChart({
  metrics,
  series,
  height = 300,
}: {
  metrics: { key: string; label: string }[];
  series: { name: string; values: Record<string, number | null> }[];
  height?: number;
}) {
  const t = useChartTheme();
  const data = metrics.map((m) => {
    const row: Record<string, string | number | null> = { metric: m.label };
    series.forEach((s, i) => {
      row[`s${i}`] = s.values[m.key] == null ? null : Math.round((s.values[m.key] as number) * 100) / 100;
    });
    return row;
  });
  return (
    <div style={{ height }} role="img" aria-label={`Per-90 comparison of ${series.map((s) => s.name).join(", ")}`}>
      <ResponsiveContainer>
        <BarChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: -12 }}>
          <CartesianGrid {...t.gridProps} />
          <XAxis dataKey="metric" {...t.axis} />
          <YAxis {...t.axis} />
          <Legend iconType="circle" wrapperStyle={{ fontSize: 11, color: t.angleTick }} />
          <Tooltip
            cursor={{ fill: t.isLight ? "rgba(15,23,42,0.04)" : "rgba(255,255,255,0.04)" }}
            content={({ active, payload, label }) => {
              if (!active || !payload?.length) return null;
              return (
                <TooltipShell title={`${String(label)} per 90`}>
                  {payload.map((p) => (
                    <p key={String(p.name)} style={{ color: p.color }}>
                      {p.name}: <span className="tabular font-mono font-semibold">{p.value == null ? "N/A" : Number(p.value).toFixed(2)}</span>
                    </p>
                  ))}
                </TooltipShell>
              );
            }}
          />
          {series.map((s, i) => (
            <Bar key={s.name} name={s.name} dataKey={`s${i}`} fill={SERIES_COLORS[i % SERIES_COLORS.length]} radius={[4, 4, 0, 0]} maxBarSize={24} />
          ))}
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
