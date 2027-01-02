import { useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, ArrowLeftRight, BarChart3, FileDown, History, Sparkles, TrendingUp, UserX } from "lucide-react";
import { api } from "@/api/client";
import { ApiError } from "@/api/errors";
import { PredictionPanel } from "./PredictionPanel";
import { ScenarioPanel } from "./ScenarioPanel";
import { WatchlistButton } from "./WatchlistButton";
import { CareerTimeline } from "./profile/CareerTimeline";
import { PerformanceDashboard } from "./profile/PerformanceDashboard";
import { LeagueValueBoard } from "./profile/LeagueValueBoard";
import { ProfileHero } from "./profile/ProfileHero";
import { ValuationAnalysisCard } from "./profile/ValuationAnalysis";
import { TrophyCabinet } from "./profile/TrophyCabinet";
import { RadarCompare, ValueAreaChart } from "@/components/charts/Charts";
import {
  Card,
  CardBody,
  CardHeader,
  ChangeBadge,
  EmptyState,
  ErrorState,
  LinkButton,
  Select,
  Skeleton,
  Stat,
} from "@/design-system";
import { formatEur, formatNum } from "@/lib/format";
import type { CompareRow, PlayerDetail } from "@/types";

const ordinal = (n: number) => {
  const s = ["th", "st", "nd", "rd"];
  const v = n % 100;
  return `${n}${s[(v - 20) % 10] || s[v] || s[0]}`;
};

/** Rule-based reading of percentile data. Deterministic and explainable: no model involved. */
function StatisticalProfile({ row, metrics }: { row: CompareRow; metrics: { key: string; label: string }[] }) {
  const scored = metrics
    .map((m) => ({ ...m, pct: row.percentile[m.key] }))
    .filter((m): m is { key: string; label: string; pct: number } => m.pct != null);

  if (scored.length < 3) {
    return (
      <p className="text-sm leading-relaxed text-mist-400">
        Not enough comparable data for this player in {row.season}. Event statistics are missing in the source or the peer group is too small for a fair percentile.
      </p>
    );
  }
  const strengths = [...scored].filter((m) => m.pct >= 75).sort((a, b) => b.pct - a.pct).slice(0, 3);
  const weaknesses = [...scored].filter((m) => m.pct <= 25).sort((a, b) => a.pct - b.pct).slice(0, 3);
  const line = (m: { label: string; pct: number }) => `${m.label} (${ordinal(m.pct)} percentile)`;

  return (
    <div className="space-y-3 text-sm leading-relaxed text-mist-300">
      <p>
        {strengths.length ? (
          <>
            <span className="font-medium text-up">Strengths:</span> {strengths.map(line).join(", ")}.
          </>
        ) : (
          "No metric stands out in the top quartile of this player’s position group."
        )}
      </p>
      <p>
        {weaknesses.length ? (
          <>
            <span className="font-medium text-down">Weaker areas:</span> {weaknesses.map(line).join(", ")}.
          </>
        ) : (
          "No metric falls in the bottom quartile of this player’s position group."
        )}
      </p>
      <p className="text-xs text-mist-500">
        Rule-based summary of {row.season} per-90 percentiles against {row.player.positionGroup === "GK" ? "goalkeepers" : "players in the same position group"} with 900+ minutes.
        {row.lowSample && " This player has fewer than 450 minutes that season, so treat it with caution."}
      </p>
    </div>
  );
}

function StatsTable({ player }: { player: PlayerDetail }) {
  const cols: { key: string; label: string; render: (s: PlayerDetail["stats"][number]) => string }[] = [
    { key: "app", label: "Apps", render: (s) => formatNum(s.appearances) },
    { key: "min", label: "Minutes", render: (s) => formatNum(s.minutes) },
    { key: "g", label: "Goals", render: (s) => formatNum(s.goals) },
    { key: "a", label: "Assists", render: (s) => formatNum(s.assists) },
    { key: "xg", label: "xG", render: (s) => formatNum(s.xg, 1) },
    { key: "xa", label: "xA", render: (s) => formatNum(s.xa, 1) },
    { key: "kp", label: "Key passes", render: (s) => formatNum(s.keyPasses) },
    { key: "pp", label: "Pass %", render: (s) => (s.passPct == null ? "N/A" : `${formatNum(s.passPct, 1)}%`) },
    { key: "t", label: "Tackles", render: (s) => formatNum(s.tackles) },
    { key: "i", label: "Interc.", render: (s) => formatNum(s.interceptions) },
  ];
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[720px] text-sm">
        <caption className="sr-only">Season-by-season statistics</caption>
        <thead className="border-b border-ink-700/60 bg-ink-900/40 text-left text-xs uppercase tracking-wide text-mist-400">
          <tr>
            <th scope="col" className="px-4 py-3 font-medium">Season</th>
            {cols.map((c) => (
              <th key={c.key} scope="col" className="px-3 py-3 text-right font-medium">
                {c.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-ink-700/40">
          {player.stats.map((s) => (
            <tr key={s.season} className="transition-colors hover:bg-ink-700/30">
              <th scope="row" className="px-4 py-2.5 text-left font-medium text-mist-100">
                {s.season}
                <span className="block text-xs font-normal text-mist-500">{s.club}</span>
              </th>
              {cols.map((c) => {
                const text = c.render(s);
                return (
                  <td key={c.key} className={`tabular px-3 py-2.5 text-right ${text === "N/A" ? "text-mist-500" : "text-mist-300"}`}>
                    {text}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="border-t border-ink-700/60 px-4 py-2.5 text-xs text-mist-500">
        “N/A” means the source does not provide the statistic. It is never treated as zero. The 2026/27 season is in progress.
      </p>
    </div>
  );
}

export default function PlayerPage() {
  const { id } = useParams();
  const playerId = Number(id);
  const validId = Number.isInteger(playerId) && playerId > 0;

  const detail = useQuery({
    queryKey: ["player", playerId],
    queryFn: () => api.player(playerId),
    enabled: validId,
    retry: (count, err) => !(err instanceof ApiError && err.status === 404) && count < 1,
  });
  const p = detail.data;

  const seasons = useMemo(() => p?.stats.map((s) => s.season) ?? [], [p]);
  const [chosen, setChosen] = useState<string | null>(null);
  const defaultSeason = useMemo(() => p?.stats.find((s) => s.minutes >= 450)?.season ?? p?.stats[0]?.season ?? null, [p]);
  const season = chosen && seasons.includes(chosen) ? chosen : defaultSeason;

  const radar = useQuery({
    queryKey: ["player-radar", playerId, season],
    queryFn: () => api.compare([playerId], season!),
    enabled: validId && !!season,
  });

  if (!validId || (detail.isError && detail.error instanceof ApiError && detail.error.status === 404)) {
    return (
      <Card>
        <EmptyState
          icon={<UserX className="h-5 w-5" aria-hidden />}
          title="Player not found"
          description="This player doesn’t exist in the database."
          action={<LinkButton to="/players" variant="primary">Browse players</LinkButton>}
        />
      </Card>
    );
  }
  if (detail.isError) {
    return (
      <Card>
        <ErrorState error={detail.error} onRetry={() => detail.refetch()} />
      </Card>
    );
  }
  if (!p) {
    return (
      <div className="space-y-6" aria-busy="true" aria-label="Loading player">
        <Skeleton className="h-4 w-24 rounded-lg" />
        <div className="overflow-hidden rounded-3xl border border-ink-700/70 bg-ink-900/70 p-6">
          <div className="grid gap-6 lg:grid-cols-[1fr_310px]">
            <div className="flex flex-col gap-5 sm:flex-row sm:items-center">
              <Skeleton className="h-28 w-28 shrink-0 rounded-[24px] sm:h-36 sm:w-36" />
              <div className="flex-1 space-y-3">
                <div className="flex gap-2">
                  <Skeleton className="h-5 w-24 rounded-full" />
                  <Skeleton className="h-5 w-28 rounded-full" />
                </div>
                <Skeleton className="h-5 w-32 rounded-lg" />
                <Skeleton className="h-11 w-56 rounded-xl" />
                <div className="flex gap-2">
                  <Skeleton className="h-8 w-36 rounded-xl" />
                  <Skeleton className="h-8 w-28 rounded-xl" />
                  <Skeleton className="h-8 w-24 rounded-xl" />
                </div>
              </div>
            </div>
            <Skeleton className="h-44 w-full rounded-2xl" />
          </div>
          <div className="mt-6 grid grid-cols-2 gap-3 border-t border-ink-700/50 pt-5 md:grid-cols-3 xl:grid-cols-6">
            {Array.from({ length: 6 }).map((_, i) => (
              <Skeleton key={i} className="h-24 w-full rounded-2xl" />
            ))}
          </div>
        </div>
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-24 w-full rounded-2xl" />
          ))}
        </div>
        <Skeleton className="h-72 w-full rounded-2xl" />
      </div>
    );
  }

  const latest = p.stats[0];
  const row = radar.data?.rows[0];
  const peakVal = p.valuations.length ? Math.max(...p.valuations.map((v) => v.value)) : null;

  return (
    <div className="space-y-6">
      <Link
        to="/players"
        className="group inline-flex items-center gap-1.5 text-xs font-medium text-mist-400 transition-colors hover:text-accent-300"
      >
        <ArrowLeft className="h-3.5 w-3.5 transition-transform group-hover:-translate-x-0.5" aria-hidden /> All players
      </Link>

      <ProfileHero
        p={p}
        actions={
          <>
            <LinkButton
              to={`/compare?ids=${p.id}`}
              variant="primary"
              className="h-10 rounded-xl px-4 transition-transform duration-200 hover:-translate-y-0.5"
              icon={<ArrowLeftRight className="h-4 w-4" aria-hidden />}
            >
              Compare with Others
            </LinkButton>
            <WatchlistButton playerId={p.id} />
            {api.reportUrl(p.id) && (
              <a
                href={api.reportUrl(p.id)!}
                className="group inline-flex h-10 items-center justify-center gap-2 rounded-xl border border-info/35 bg-info/10 px-4 text-sm font-medium text-info backdrop-blur-md transition-all duration-200 hover:-translate-y-0.5 hover:border-info/60 hover:bg-info/15 hover:shadow-[0_10px_28px_-12px_rgba(96,165,250,0.5)] active:translate-y-0"
              >
                <FileDown className="h-4 w-4 transition-transform duration-200 group-hover:translate-y-0.5" aria-hidden />
                PDF Report
              </a>
            )}
          </>
        }
      />

      {/* Player Performance & Valuation Snapshot Row */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Stat
          label="Peak recorded value"
          value={peakVal != null ? formatEur(peakVal) : "N/A"}
          hint={p.valuations.length ? `Highest of ${p.valuations.length} snapshots` : "No history"}
          icon={<TrendingUp className="h-4 w-4 text-accent-400" aria-hidden />}
        />
        <Stat
          label="12-month change"
          value={<ChangeBadge ratio={p.valueChange12m} />}
          hint="Recorded valuations only"
          icon={<History className="h-4 w-4 text-info" aria-hidden />}
        />
        <Stat
          label={`Minutes ${latest?.season ?? ""}`.trim()}
          value={latest ? formatNum(latest.minutes) : "N/A"}
          hint={latest ? `${latest.appearances} appearances` : "No match statistics loaded"}
          icon={<BarChart3 className="h-4 w-4 text-mist-400" aria-hidden />}
        />
        <Stat
          label="Goals + assists"
          value={latest ? formatNum(latest.goals + latest.assists) : "N/A"}
          hint={latest?.season ?? "No match statistics loaded"}
          icon={<Sparkles className="h-4 w-4 text-accent-400" aria-hidden />}
        />
      </div>

      <div className="grid items-start gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader title="Recorded value history" subtitle="Valuations over time, a view of this player’s development trajectory" />
          <CardBody>
            {p.valuations.length < 2 ? (
              <EmptyState title="Not enough history" description="This player has fewer than two recorded valuations." />
            ) : (
              <ValueAreaChart data={p.valuations.map((v) => ({ date: v.date, value: v.value }))} name="Recorded value" />
            )}
          </CardBody>
        </Card>

        <PredictionPanel playerId={playerId} />
      </div>

      <div className="grid items-start gap-6 xl:grid-cols-[1fr_340px]">
        <ValuationAnalysisCard playerId={playerId} />
        <LeagueValueBoard leagueId={p.leagueId} league={p.league} currentId={p.id} />
      </div>

      <PerformanceDashboard playerId={playerId} group={p.positionGroup} />

      <TrophyCabinet playerId={playerId} />

      <CareerTimeline playerId={playerId} />

      <ScenarioPanel playerId={playerId} />

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader
            title="Performance profile"
            subtitle="Percentile rank vs players in the same position group (900+ minutes)"
            action={
              seasons.length > 0 && (
                <div className="w-32">
                  <Select aria-label="Season" value={season ?? ""} onChange={(e) => setChosen(e.target.value)}>
                    {seasons.map((s) => (
                      <option key={s} value={s}>
                        {s}
                      </option>
                    ))}
                  </Select>
                </div>
              )
            }
          />
          <CardBody>
            {!season ? (
              <EmptyState title="No season statistics" description="No statistics are recorded for this player." />
            ) : radar.isError ? (
              <ErrorState error={radar.error} onRetry={() => radar.refetch()} />
            ) : !radar.data || !row ? (
              <Skeleton className="h-80 w-full" />
            ) : (
              <>
                <RadarCompare metrics={radar.data.metrics} series={[{ name: p.name, values: row.percentile }]} />
                {radar.data.metrics.some((m) => row.percentile[m.key] == null) && (
                  <p className="mt-2 text-xs text-mist-500">
                    Metrics without data are drawn at the centre of the chart; they are not zero values.
                  </p>
                )}
              </>
            )}
          </CardBody>
        </Card>

        <Card>
          <CardHeader title="Statistical analysis" subtitle="Rule-based, from the percentiles on the left" />
          <CardBody>
            {row && radar.data ? <StatisticalProfile row={row} metrics={radar.data.metrics} /> : <Skeleton className="h-28 w-full" />}
          </CardBody>
        </Card>
      </div>

      <Card className="overflow-hidden">
        <CardHeader title="Season-by-season statistics" subtitle="Totals per season" />
        {p.stats.length ? <StatsTable player={p} /> : <EmptyState title="No statistics" description="No season statistics are recorded for this player." />}
      </Card>
    </div>
  );
}
