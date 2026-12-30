import { useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { keepPreviousData, useQueries, useQuery } from "@tanstack/react-query";
import { AlertTriangle, Plus, Scale, X } from "lucide-react";
import { api } from "@/api/client";
import { PageHeader } from "@/components/PageHeader";
import { PlayerAvatar } from "@/components/PlayerBits";
import { GroupedBarChart, RadarCompare } from "@/components/charts/Charts";
import { SERIES_COLORS } from "@/components/charts/theme";
import { Card, CardBody, CardHeader, EmptyState, ErrorState, Field, Select, Skeleton, TextInput } from "@/design-system";
import { cn } from "@/lib/cn";
import { formatEur, formatNum } from "@/lib/format";
import { CareerComparison } from "./CareerComparison";
import type { CompareResult, CompareRow } from "@/types";

const MAX = 4;
const DEFAULT_SEASON = "2025/26";

interface TableRow {
  label: string;
  hint?: string;
  values: (number | null)[];
  format: (v: number) => string;
  /** which direction counts as "better"; null = descriptive row, no highlight */
  better: "high" | "low" | null;
}

function buildRows(rows: CompareRow[]): TableRow[] {
  const p90 = (key: string) => rows.map((r) => r.per90[key] ?? null);
  const f2 = (v: number) => v.toFixed(2);
  return [
    { label: "Recorded market value", values: rows.map((r) => r.player.currentValue), format: (v) => formatEur(v), better: null },
    { label: "Age", values: rows.map((r) => r.player.age), format: (v) => String(v), better: null },
    { label: "Minutes played", values: rows.map((r) => r.minutes), format: (v) => formatNum(v), better: null },
    { label: "Goals", values: rows.map((r) => r.stat?.goals ?? null), format: (v) => formatNum(v), better: null },
    { label: "Assists", values: rows.map((r) => r.stat?.assists ?? null), format: (v) => formatNum(v), better: null },
    { label: "Goals / 90", values: p90("goals90"), format: f2, better: "high" },
    { label: "Assists / 90", values: p90("assists90"), format: f2, better: "high" },
    { label: "xG / 90", values: p90("xg90"), format: f2, better: "high" },
    { label: "xA / 90", values: p90("xa90"), format: f2, better: "high" },
    { label: "Key passes / 90", values: p90("keyPasses90"), format: f2, better: "high" },
    { label: "Pass completion %", values: p90("passPct"), format: (v) => `${v.toFixed(1)}%`, better: "high" },
    { label: "Tackles / 90", values: p90("tackles90"), format: f2, better: "high" },
    { label: "Interceptions / 90", values: p90("interceptions90"), format: f2, better: "high" },
    {
      label: "Consistency",
      hint: "Std. deviation of goals+assists per 90 across seasons with 450+ minutes. Lower is steadier.",
      values: rows.map((r) => r.consistency),
      format: f2,
      better: "low",
    },
    {
      label: "Value for money",
      hint: "Goals+assists per 90 per €1M of recorded value. Needs 450+ minutes.",
      values: rows.map((r) => r.valueForMoney),
      format: f2,
      better: "high",
    },
  ];
}

/** Deterministic text built from the table. Not model-generated, and labelled as such. */
function summarise(rows: CompareRow[], table: TableRow[]): string[] {
  const out: string[] = [];
  const leader = (label: string) => {
    const t = table.find((r) => r.label === label);
    if (!t || t.better == null) return null;
    const valid = t.values.map((v, i) => ({ v, i })).filter((x): x is { v: number; i: number } => x.v != null);
    if (valid.length < 2) return null;
    const sorted = [...valid].sort((a, b) => (t.better === "high" ? b.v - a.v : a.v - b.v));
    if (sorted[0].v === sorted[1].v) return null; // tie: no leader
    return { name: rows[sorted[0].i].player.name, text: t.format(sorted[0].v) };
  };
  const bits: [string, string][] = [
    ["Goals / 90", "scores most often per 90"],
    ["Assists / 90", "creates the most assists per 90"],
    ["Key passes / 90", "makes the most key passes per 90"],
    ["Tackles / 90", "wins the most tackles per 90"],
    ["Consistency", "is the most consistent contributor"],
    ["Value for money", "gives the most output per €1M of value"],
  ];
  for (const [label, phrase] of bits) {
    const l = leader(label);
    if (l) out.push(`${l.name} ${phrase} (${l.text}).`);
  }
  const groups = new Set(rows.map((r) => r.player.positionGroup));
  if (groups.size > 1) out.push("These players play different roles, so raw numbers favour attackers on attacking metrics. Read the radar percentiles, which are measured within each player’s own position group.");
  const low = rows.filter((r) => r.lowSample).map((r) => r.player.name);
  if (low.length) out.push(`${low.join(", ")} ${low.length > 1 ? "have" : "has"} under 450 minutes this season, so per-90 figures are unreliable.`);
  if (!out.length) out.push("The selected players are level on every comparable metric, or the data needed to rank them is missing.");
  return out;
}

function PlayerPicker({ selected, onAdd, disabled }: { selected: number[]; onAdd: (id: number) => void; disabled: boolean }) {
  const [q, setQ] = useState("");
  const term = q.trim();
  const search = useQuery({
    queryKey: ["picker", term],
    queryFn: () => api.searchPlayers({ q: term, pageSize: 6, sort: "currentValue", dir: "desc" }),
    enabled: term.length >= 2,
    placeholderData: keepPreviousData,
  });
  return (
    <div>
      <Field label="Add a player">
        <TextInput
          placeholder={disabled ? `Maximum of ${MAX} players reached` : "Search by name or club…"}
          value={q}
          disabled={disabled}
          onChange={(e) => setQ(e.target.value)}
        />
      </Field>
      {term.length >= 2 && !disabled && (
        <div className="mt-2 overflow-hidden rounded-lg border border-ink-700 bg-ink-900">
          {search.isError ? (
            <ErrorState error={search.error} onRetry={() => search.refetch()} />
          ) : !search.data ? (
            <div className="space-y-2 p-3">
              <Skeleton className="h-8 w-full" />
              <Skeleton className="h-8 w-full" />
            </div>
          ) : search.data.items.length === 0 ? (
            <p className="px-4 py-3 text-xs text-mist-400">No players match “{term}”.</p>
          ) : (
            <ul className="divide-y divide-ink-700/60">
              {search.data.items.map((p) => {
                const already = selected.includes(p.id);
                return (
                  <li key={p.id}>
                    <button
                      type="button"
                      disabled={already}
                      onClick={() => {
                        onAdd(p.id);
                        setQ("");
                      }}
                      className="flex w-full items-center gap-3 px-3 py-2 text-left hover:bg-ink-800 disabled:opacity-40"
                    >
                      <PlayerAvatar name={p.name} src={p.imageUrl} size="sm" />
                      <span className="min-w-0 flex-1">
                        <span className="block truncate text-sm text-mist-100">{p.name}</span>
                        <span className="block truncate text-xs text-mist-400">
                          {p.position} · {p.club} · {p.age}
                        </span>
                      </span>
                      <span className="tabular text-xs text-mist-300">{already ? "Added" : formatEur(p.currentValue)}</span>
                      {!already && <Plus className="h-4 w-4 text-accent-400" aria-hidden />}
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}

export default function ComparePage() {
  const [params, setParams] = useSearchParams();
  const ids = useMemo(
    () =>
      [...new Set((params.get("ids") ?? "").split(",").map(Number).filter((n) => Number.isInteger(n) && n > 0))].slice(0, MAX),
    [params],
  );
  const options = useQuery({ queryKey: ["filter-options"], queryFn: () => api.filterOptions() });
  const seasonList = options.data?.seasons;
  const wanted = params.get("season") ?? DEFAULT_SEASON;
  // Only ever ask for a season that exists; fall back to the newest loaded one.
  const season = !seasonList ? wanted : seasonList.includes(wanted) ? wanted : (seasonList[seasonList.length - 1] ?? wanted);
  const noSeasons = seasonList != null && seasonList.length === 0;
  const cmp = useQuery<CompareResult>({
    queryKey: ["compare", ids, season],
    queryFn: () => api.compare(ids, season),
    enabled: ids.length >= 1 && seasonList != null && !noSeasons,
    placeholderData: keepPreviousData,
    retry: false,
  });

  // Names for the selection list even when the per-season comparison is unavailable.
  const fallback = useQueries({ queries: ids.map((id) => ({ queryKey: ["player", id], queryFn: () => api.player(id) })) });

  const setIds = (next: number[]) =>
    setParams(
      (prev) => {
        const p = new URLSearchParams(prev);
        if (next.length) p.set("ids", next.join(","));
        else p.delete("ids");
        return p;
      },
      { replace: true },
    );
  const setSeason = (s: string) =>
    setParams(
      (prev) => {
        const p = new URLSearchParams(prev);
        p.set("season", s);
        return p;
      },
      { replace: true },
    );

  const rows = cmp.data?.rows;
  const ready = ids.length >= 2 && rows && rows.length === ids.length;
  const table = useMemo(() => (rows ? buildRows(rows) : []), [rows]);
  const summary = useMemo(() => (rows && ids.length >= 2 ? summarise(rows, table) : []), [rows, table, ids.length]);
  const series = rows?.map((r) => ({ name: r.player.name, values: r.percentile })) ?? [];
  const barMetrics = [
    { key: "goals90", label: "Goals" },
    { key: "assists90", label: "Assists" },
    { key: "xg90", label: "xG" },
    { key: "xa90", label: "xA" },
  ];

  return (
    <>
      <PageHeader
        title="Player comparison"
        description="Compare 2–4 players over the same season. Statistics are normalised per 90 minutes to account for playing time."
      />

      <div className="grid gap-6 lg:grid-cols-[360px_1fr]">
        <Card className="self-start">
          <CardHeader title="Selection" subtitle={`${ids.length} of ${MAX} players`} />
          <CardBody className="space-y-4">
            <Field label="Season">
              <Select value={season} onChange={(e) => setSeason(e.target.value)} aria-label="Season">
                {(options.data?.seasons ?? [DEFAULT_SEASON]).map((s) => (
                  <option key={s} value={s}>
                    {s}
                    {s === "2026/27" ? " (in progress)" : ""}
                  </option>
                ))}
              </Select>
            </Field>

            {ids.length > 0 && (
              <ul className="space-y-2">
                {ids.map((id, i) => {
                  const r = rows?.find((x) => x.player.id === id);
                  return (
                    <li key={id} className="flex items-center gap-3 rounded-lg border border-ink-700 bg-ink-900/60 px-3 py-2">
                      <span className="h-2.5 w-2.5 shrink-0 rounded-full" style={{ background: SERIES_COLORS[i % SERIES_COLORS.length] }} aria-hidden />
                      <span className="min-w-0 flex-1">
                        {r || fallback[i]?.data ? (
                          <Link to={`/players/${id}`} className="block truncate text-sm font-medium text-mist-100 hover:text-accent-300">
                            {r?.player.name ?? fallback[i]?.data?.name}
                          </Link>
                        ) : (
                          <Skeleton className="h-4 w-28" />
                        )}
                        {(r?.player ?? fallback[i]?.data) && <span className="block truncate text-xs text-mist-400">{(r?.player ?? fallback[i]?.data)!.position} · {(r?.player ?? fallback[i]?.data)!.club}</span>}
                      </span>
                      <button
                        type="button"
                        onClick={() => setIds(ids.filter((x) => x !== id))}
                        aria-label={`Remove ${r?.player.name ?? "player"}`}
                        className="rounded p-1 text-mist-400 hover:bg-ink-700 hover:text-mist-100"
                      >
                        <X className="h-4 w-4" aria-hidden />
                      </button>
                    </li>
                  );
                })}
              </ul>
            )}

            <PlayerPicker selected={ids} onAdd={(id) => setIds([...ids, id])} disabled={ids.length >= MAX} />
          </CardBody>
        </Card>

        <div className="min-w-0 space-y-6">
          {cmp.isError ? (
            <Card>
              <ErrorState error={cmp.error} onRetry={() => cmp.refetch()} />
            </Card>
          ) : noSeasons && ids.length >= 2 ? (
            <>
              <Card>
                <EmptyState
                  icon={<Scale className="h-5 w-5" aria-hidden />}
                  title="Per-90 statistics unavailable"
                  description="No match statistics are loaded, so radar and per-90 comparisons cannot be drawn. Recorded value and career data are compared below."
                />
              </Card>
              <CareerComparison ids={ids} />
            </>
          ) : ids.length < 2 ? (
            <Card>
              <EmptyState
                icon={<Scale className="h-5 w-5" aria-hidden />}
                title={ids.length === 0 ? "Pick players to compare" : "Add at least one more player"}
                description="Search for players on the left, or tick players in the Players list and choose Compare."
              />
            </Card>
          ) : !ready ? (
            <div className="space-y-6" aria-busy="true">
              <Skeleton className="h-96 w-full" />
              <Skeleton className="h-72 w-full" />
            </div>
          ) : (
            <>
              {rows.some((r) => r.stat == null) && (
                <div role="alert" className="flex items-start gap-2 rounded-lg border border-warn/25 bg-warn/[0.07] px-4 py-3 text-xs text-warn">
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden />
                  <span>
                    {rows.filter((r) => r.stat == null).map((r) => r.player.name).join(", ")} {rows.filter((r) => r.stat == null).length > 1 ? "have" : "has"} no statistics for {season}, so only profile fields are shown for them.
                  </span>
                </div>
              )}

              <div className="grid gap-6 xl:grid-cols-2">
                <Card>
                  <CardHeader title="Performance radar" subtitle="Percentile vs own position group (900+ minutes)" />
                  <CardBody>
                    <RadarCompare metrics={cmp.data!.metrics} series={series} />
                    <p className="mt-2 text-xs text-mist-500">Metrics without data are drawn at the centre; they are not zero values.</p>
                  </CardBody>
                </Card>
                <Card>
                  <CardHeader title="Attacking output per 90" subtitle={`${season}, raw rates`} />
                  <CardBody>
                    <GroupedBarChart metrics={barMetrics} series={series.map((s, i) => ({ name: s.name, values: rows[i].per90 }))} />
                  </CardBody>
                </Card>
              </div>

              <Card>
                <CardHeader title="Summary" subtitle="Auto-generated from the figures below. Rule-based, not a model assessment." />
                <CardBody>
                  <ul className="list-disc space-y-1.5 pl-5 text-sm leading-relaxed text-mist-300 marker:text-accent-500">
                    {summary.map((s) => (
                      <li key={s}>{s}</li>
                    ))}
                  </ul>
                </CardBody>
              </Card>

              <CareerComparison ids={ids} />

              <Card className="overflow-hidden">
                <CardHeader title="Statistical comparison" subtitle={`${season}. The best value per row is highlighted where “better” is meaningful.`} />
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[560px] text-sm">
                    <caption className="sr-only">Side-by-side statistics</caption>
                    <thead className="border-b border-ink-700/60 bg-ink-900/40">
                      <tr>
                        <th scope="col" className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wide text-mist-400">
                          Metric
                        </th>
                        {rows.map((r, i) => (
                          <th key={r.player.id} scope="col" className="px-4 py-3 text-right text-xs font-medium">
                            <span className="inline-flex items-center gap-2 text-mist-100">
                              <span className="h-2 w-2 rounded-full" style={{ background: SERIES_COLORS[i % SERIES_COLORS.length] }} aria-hidden />
                              {r.player.name}
                            </span>
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-ink-700/40">
                      {table.map((t) => {
                        const valid = t.values.filter((v): v is number => v != null);
                        const best = t.better && valid.length > 1 ? (t.better === "high" ? Math.max(...valid) : Math.min(...valid)) : null;
                        const tie = best != null && valid.filter((v) => v === best).length > 1;
                        return (
                          <tr key={t.label} className="hover:bg-ink-800/40">
                            <th scope="row" className="px-4 py-2.5 text-left font-normal text-mist-300" title={t.hint}>
                              {t.label}
                              {t.hint && <span className="ml-1 cursor-help text-mist-500">ⓘ</span>}
                            </th>
                            {t.values.map((v, i) => (
                              <td
                                key={rows[i].player.id}
                                className={cn(
                                  "tabular px-4 py-2.5 text-right",
                                  v == null ? "text-mist-500" : "text-mist-100",
                                  v != null && v === best && !tie && "font-semibold text-accent-300",
                                )}
                              >
                                {v == null ? "N/A" : t.format(v)}
                              </td>
                            ))}
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </Card>
            </>
          )}
        </div>
      </div>
    </>
  );
}
