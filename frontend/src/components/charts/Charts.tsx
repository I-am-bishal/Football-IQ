import type { ReactNode } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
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
import { AXIS, GRID, GROUP_COLORS, SERIES_COLORS } from "./theme";

/** Dark tooltip shell shared by every chart. */
function TooltipShell({ title, children }: { title?: ReactNode; children: ReactNode }) {
  return (
    <div className="rounded-lg border border-ink-600 bg-ink-900/95 px-3 py-2 text-xs shadow-card backdrop-blur">
      {title && <p className="mb-1 font-medium text-mist-100">{title}</p>}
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
  return (
    <div style={{ height }} role="img" aria-label={`${name} over time`}>
      <ResponsiveContainer>
        <AreaChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
          <defs>
            <linearGradient id="areaFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="var(--chart-accent)" stopOpacity={0.28} />
              <stop offset="100%" stopColor="var(--chart-accent)" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid {...GRID} />
          <XAxis dataKey="date" tickFormatter={formatMonth} {...AXIS} minTickGap={32} />
          <YAxis tickFormatter={(v: number) => formatEur(v)} width={56} {...AXIS} />
          <Tooltip
            cursor={{ stroke: "var(--chart-cursor)" }}
            content={({ active, payload }) => {
              if (!active || !payload?.length) return null;
              const p = payload[0].payload as TimePoint;
              return (
                <TooltipShell title={new Date(p.date).toLocaleDateString("en-GB", { month: "long", year: "numeric" })}>
                  <p>
                    {name}: <span className="tabular font-medium text-mist-100">{formatEur(p.value, false)}</span>
                  </p>
                </TooltipShell>
              );
            }}
          />
          <Area type="monotone" dataKey="value" stroke="var(--chart-accent)" strokeWidth={2} fill="url(#areaFill)" dot={{ r: 2.5, fill: "var(--chart-accent)", strokeWidth: 0 }} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

// ---------- vertical bars (distribution) ----------
export function CountBarChart({ data, height = 240 }: { data: { label: string; count: number }[]; height?: number }) {
  return (
    <div style={{ height }} role="img" aria-label="Number of players per market value bracket">
      <ResponsiveContainer>
        <BarChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: -12 }}>
          <CartesianGrid {...GRID} />
          <XAxis dataKey="label" {...AXIS} interval={0} />
          <YAxis allowDecimals={false} {...AXIS} />
          <Tooltip
            cursor={{ fill: "rgba(255,255,255,0.03)" }}
            content={({ active, payload }) => {
              if (!active || !payload?.length) return null;
              const p = payload[0].payload as { label: string; count: number };
              return (
                <TooltipShell title={p.label}>
                  <p>
                    Players: <span className="tabular font-medium text-mist-100">{p.count}</span>
                  </p>
                </TooltipShell>
              );
            }}
          />
          <Bar dataKey="count" fill="var(--chart-accent)" radius={[4, 4, 0, 0]} maxBarSize={44} />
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
  return (
    <div style={{ height }} role="img" aria-label={valueLabel}>
      <ResponsiveContainer>
        <BarChart data={data} layout="vertical" margin={{ top: 4, right: 16, bottom: 0, left: 8 }}>
          <CartesianGrid {...GRID} horizontal={false} vertical />
          <XAxis type="number" tickFormatter={(v: number) => formatEur(v)} {...AXIS} />
          <YAxis type="category" dataKey="label" width={104} {...AXIS} />
          <Tooltip
            cursor={{ fill: "rgba(255,255,255,0.03)" }}
            content={({ active, payload }) => {
              if (!active || !payload?.length) return null;
              const p = payload[0].payload as { label: string; value: number; sub?: string };
              return (
                <TooltipShell title={p.label}>
                  <p>
                    {valueLabel}: <span className="tabular font-medium text-mist-100">{formatEur(p.value)}</span>
                  </p>
                  {p.sub && <p>{p.sub}</p>}
                </TooltipShell>
              );
            }}
          />
          <Bar dataKey="value" fill="var(--chart-accent)" radius={[0, 4, 4, 0]} maxBarSize={22} />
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

export function AgeValueScatter({ data, height = 300 }: { data: AgePoint[]; height?: number }) {
  return (
    <div style={{ height }} role="img" aria-label="Scatter plot of player age against market value, log scale">
      <ResponsiveContainer>
        <ScatterChart margin={{ top: 8, right: 12, bottom: 4, left: 0 }}>
          <CartesianGrid stroke="var(--chart-grid)" strokeDasharray="3 3" />
          <XAxis type="number" dataKey="age" name="Age" domain={[16, 38]} {...AXIS} />
          <YAxis
            type="number"
            dataKey="value"
            name="Value"
            scale="log"
            domain={[50_000, "auto"]}
            allowDataOverflow
            tickFormatter={(v: number) => formatEur(v)}
            width={56}
            {...AXIS}
          />
          <ZAxis range={[28, 28]} />
          <Legend iconType="circle" wrapperStyle={{ fontSize: 11, color: "var(--chart-axis)" }} />
          <Tooltip
            cursor={{ strokeDasharray: "3 3", stroke: "var(--chart-cursor)" }}
            content={({ active, payload }) => {
              if (!active || !payload?.length) return null;
              const p = payload[0].payload as AgePoint;
              return (
                <TooltipShell title={p.name}>
                  <p>Age {p.age}</p>
                  <p>
                    Recorded value: <span className="tabular font-medium text-mist-100">{formatEur(p.value)}</span>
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
              fillOpacity={0.65}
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
  /** metric key -> 0-100 percentile; null/undefined = no data */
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
          <PolarGrid stroke="var(--chart-grid)" />
          <PolarAngleAxis dataKey="metric" tick={{ fill: "var(--chart-text)", fontSize: 11 }} />
          <PolarRadiusAxis domain={[0, 100]} tick={false} axisLine={false} />
          {series.map((s, i) => (
            <Radar
              key={s.name}
              name={s.name}
              dataKey={`s${i}`}
              stroke={SERIES_COLORS[i % SERIES_COLORS.length]}
              fill={SERIES_COLORS[i % SERIES_COLORS.length]}
              fillOpacity={series.length === 1 ? 0.25 : 0.12}
              strokeWidth={2}
            />
          ))}
          {series.length > 1 && <Legend iconType="circle" wrapperStyle={{ fontSize: 11, color: "var(--chart-text)" }} />}
          <Tooltip
            content={({ active, payload, label }) => {
              if (!active || !payload?.length) return null;
              return (
                <TooltipShell title={String(label)}>
                  {payload.map((p) => (
                    <p key={String(p.name)} style={{ color: p.color }}>
                      {p.name}: <span className="tabular font-medium">{Math.round(Number(p.value))}th percentile</span>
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
          <CartesianGrid {...GRID} />
          <XAxis dataKey="metric" {...AXIS} />
          <YAxis {...AXIS} />
          <Legend iconType="circle" wrapperStyle={{ fontSize: 11, color: "var(--chart-text)" }} />
          <Tooltip
            cursor={{ fill: "rgba(255,255,255,0.03)" }}
            content={({ active, payload, label }) => {
              if (!active || !payload?.length) return null;
              return (
                <TooltipShell title={`${String(label)} per 90`}>
                  {payload.map((p) => (
                    <p key={String(p.name)} style={{ color: p.color }}>
                      {p.name}: <span className="tabular font-medium">{p.value == null ? "N/A" : Number(p.value).toFixed(2)}</span>
                    </p>
                  ))}
                </TooltipShell>
              );
            }}
          />
          {series.map((s, i) => (
            <Bar key={s.name} name={s.name} dataKey={`s${i}`} fill={SERIES_COLORS[i % SERIES_COLORS.length]} radius={[3, 3, 0, 0]} maxBarSize={22} />
          ))}
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

// ---------- goals and assists per season ----------
export function SeasonOutputChart({ data, height = 280 }: { data: { season: string; goals: number; assists: number }[]; height?: number }) {
  return (
    <div style={{ height }} role="img" aria-label="Goals and assists per season">
      <ResponsiveContainer>
        <BarChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: -16 }}>
          <CartesianGrid {...GRID} />
          <XAxis dataKey="season" {...AXIS} minTickGap={12} />
          <YAxis allowDecimals={false} {...AXIS} />
          <Legend iconType="circle" wrapperStyle={{ fontSize: 11, color: "var(--chart-text)" }} />
          <Tooltip
            cursor={{ fill: "rgb(var(--mist-100) / 0.05)" }}
            content={({ active, payload, label }) => {
              if (!active || !payload?.length) return null;
              return (
                <TooltipShell title={String(label)}>
                  {payload.map((p) => (
                    <p key={String(p.name)} style={{ color: p.color }}>
                      {p.name}: <span className="tabular font-medium">{String(p.value)}</span>
                    </p>
                  ))}
                </TooltipShell>
              );
            }}
          />
          <Bar name="Goals" dataKey="goals" fill={SERIES_COLORS[0]} radius={[4, 4, 0, 0]} maxBarSize={26} animationDuration={900} />
          <Bar name="Assists" dataKey="assists" fill={SERIES_COLORS[1]} radius={[4, 4, 0, 0]} maxBarSize={26} animationDuration={900} animationBegin={150} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

// ---------- recorded value of several players over time (comparison) ----------
export function MultiValueChart({ series, height = 300 }: { series: { name: string; points: { date: string; value: number }[] }[]; height?: number }) {
  // One row per distinct month so different players' valuation dates line up on a shared time axis.
  const month = (d: string) => d.slice(0, 7);
  const rows = new Map<string, Record<string, number | string>>();
  series.forEach((s, i) =>
    s.points.forEach((p) => {
      const m = month(p.date);
      const r = rows.get(m) ?? { month: m, t: new Date(`${m}-01`).getTime() };
      r[`s${i}`] = p.value;
      rows.set(m, r);
    }),
  );
  const data = [...rows.values()].sort((a, b) => Number(a.t) - Number(b.t));
  return (
    <div style={{ height }} role="img" aria-label={`Recorded value over time: ${series.map((s) => s.name).join(", ")}`}>
      <ResponsiveContainer>
        <LineChart data={data} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
          <CartesianGrid {...GRID} />
          <XAxis dataKey="t" type="number" scale="time" domain={["dataMin", "dataMax"]} tickFormatter={(t: number) => new Date(t).getFullYear().toString()} {...AXIS} minTickGap={32} />
          <YAxis tickFormatter={(v: number) => formatEur(v)} width={56} {...AXIS} />
          <Legend iconType="circle" wrapperStyle={{ fontSize: 11, color: "var(--chart-text)" }} />
          <Tooltip
            cursor={{ stroke: "var(--chart-cursor)" }}
            content={({ active, payload }) => {
              if (!active || !payload?.length) return null;
              const t = (payload[0].payload as { t: number }).t;
              return (
                <TooltipShell title={new Date(t).toLocaleDateString("en-GB", { month: "long", year: "numeric" })}>
                  {payload.map((p) => (
                    <p key={String(p.name)} style={{ color: p.color }}>
                      {p.name}: <span className="tabular font-medium">{formatEur(Number(p.value), false)}</span>
                    </p>
                  ))}
                </TooltipShell>
              );
            }}
          />
          {series.map((s, i) => (
            <Line key={s.name} name={s.name} dataKey={`s${i}`} type="monotone" stroke={SERIES_COLORS[i % SERIES_COLORS.length]} strokeWidth={2} dot={false} connectNulls animationDuration={900} />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
