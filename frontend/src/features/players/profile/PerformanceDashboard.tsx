import { lazy, Suspense } from "react";
import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { BarChart3 } from "lucide-react";
import { api } from "@/api/client";
import { CountUp } from "@/components/fx/CountUp";
import { Reveal } from "@/components/fx/Reveal";
import { Card, CardBody, CardHeader, EmptyState, ErrorState, Skeleton } from "@/design-system";
import { formatNum } from "@/lib/format";
import type { PositionGroup } from "@/types";
import { SeasonGauge } from "./SeasonGauge";
import { SourceNote, Unavailable } from "./bits";

const SeasonOutputChart = lazy(() => import("@/components/charts/Charts").then((m) => ({ default: m.SeasonOutputChart })));

function Counter({ label, value, hint, delay }: { label: string; value: number | null | undefined; hint?: string; delay: number }) {
  return (
    <Reveal index={delay}>
      <div className="glass rounded-2xl p-4">
        <p className="text-[11px] font-medium uppercase tracking-wide text-mist-500">{label}</p>
        <p className="tabular mt-1 text-2xl font-semibold text-mist-100">
          {value == null ? <Unavailable why="Not recorded in the loaded data" /> : <CountUp value={value} format={formatNum} />}
        </p>
        {hint && <p className="mt-0.5 text-[11px] text-mist-500">{hint}</p>}
      </div>
    </Reveal>
  );
}

export function PerformanceDashboard({ playerId, group }: { playerId: number; group: PositionGroup }) {
  const q = useQuery({ queryKey: ["performance", playerId], queryFn: () => api.performance(playerId) });
  const d = q.data;
  const t = d?.totals;
  const maxComp = Math.max(1, ...(d?.byCompetition.map((c) => c.goals + c.assists) ?? [1]));
  return (
    <Card>
      <CardHeader title="Goals and performance statistics" subtitle={d?.available ? `Loaded data: ${d.firstSeason} to ${d.lastSeason}` : "Career output"} />
      {q.isLoading ? (
        <CardBody><Skeleton className="h-64 w-full" /></CardBody>
      ) : q.isError ? (
        <ErrorState error={q.error} onRetry={() => void q.refetch()} />
      ) : !d?.available || !t ? (
        <EmptyState icon={<BarChart3 className="h-5 w-5" aria-hidden />} title="Data unavailable" description="No match statistics (goals, assists, appearances, cards) are loaded for this player. They appear here once an appearances file is imported." />
      ) : (
        <CardBody className="space-y-6">
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
            <Counter label="Goals" value={t.goals} delay={0} />
            <Counter label="Assists" value={t.assists} delay={1} />
            <Counter label="Appearances" value={t.appearances} delay={2} />
            <Counter label="Minutes played" value={t.minutes} delay={3} />
            <Counter label="Yellow cards" value={t.yellowCards} delay={4} />
            <Counter label="Red cards" value={t.redCards} delay={5} />
            <Counter label="International goals" value={t.internationalGoals} delay={6} />
            {group === "GK" ? <Counter label="Clean sheets" value={t.cleanSheets} delay={7} /> : (
              <Reveal index={7}>
                <div className="glass rounded-2xl p-4">
                  <p className="text-[11px] font-medium uppercase tracking-wide text-mist-500">Average rating</p>
                  <p className="tabular mt-1 text-2xl font-semibold text-mist-100">{t.averageRating == null ? <Unavailable /> : t.averageRating.toFixed(2)}</p>
                  {t.averageRating != null && <p className="mt-0.5 text-[11px] text-mist-500">{t.ratedRows} of {t.totalRows} seasons rated</p>}
                </div>
              </Reveal>
            )}
          </div>

          <div>
            <div className="grid items-stretch gap-4 lg:grid-cols-[2fr_1fr]">
              <div className="glass rounded-2xl p-4">
                <h3 className="mb-2 text-sm font-medium text-mist-100">Goals and assists per season</h3>
                <Suspense fallback={<Skeleton className="h-64 w-full" />}>
                  <SeasonOutputChart data={d.bySeason.map((s) => ({ season: s.season, goals: s.goals, assists: s.assists }))} />
                </Suspense>
              </div>
              {d.bySeason.length > 0 && <SeasonGauge season={d.bySeason[d.bySeason.length - 1]!.season} goals={d.bySeason[d.bySeason.length - 1]!.goals} assists={d.bySeason[d.bySeason.length - 1]!.assists} />}
            </div>
          </div>

          <div>
            <h3 className="mb-3 text-sm font-medium text-mist-100">By competition</h3>
            <ul className="space-y-2.5">
              {d.byCompetition.slice(0, 8).map((c, i) => (
                <li key={c.competition}>
                  <div className="mb-1 flex items-baseline justify-between gap-3 text-xs">
                    <span className="truncate font-medium text-mist-100">{c.competition}</span>
                    <span className="tabular shrink-0 text-mist-400">{c.goals} goals · {c.assists} assists · {c.appearances} apps</span>
                  </div>
                  <div className="h-2 overflow-hidden rounded-full bg-ink-700/60">
                    <motion.div
                      className="h-full rounded-full bg-gradient-to-r from-accent-500 to-info"
                      initial={{ width: 0 }}
                      whileInView={{ width: `${Math.max(3, ((c.goals + c.assists) / maxComp) * 100)}%` }}
                      viewport={{ once: true }}
                      transition={{ duration: 0.8, delay: i * 0.06, ease: [0.22, 1, 0.36, 1] }}
                    />
                  </div>
                </li>
              ))}
            </ul>
          </div>
          <SourceNote sources={d.sources} lastUpdated={d.lastUpdated} extra={d.note} />
        </CardBody>
      )}
    </Card>
  );
}
