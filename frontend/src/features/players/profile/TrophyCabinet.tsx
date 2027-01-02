import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import {
  Award,
  Crown,
  ExternalLink,
  FileSpreadsheet,
  Flag,
  Footprints,
  Globe2,
  Medal,
  ScrollText,
  Star,
  Trophy,
  type LucideIcon,
} from "lucide-react";
import { api } from "@/api/client";
import { CountUp } from "@/components/fx/CountUp";
import { Badge, Card, CardBody, CardHeader, ErrorState, Skeleton } from "@/design-system";
import { cn } from "@/lib/cn";
import { formatNum } from "@/lib/format";
import { EASE } from "@/lib/motion";
import type { AchievementCategory, AchievementItem } from "@/types";
import { SourceNote, Unavailable } from "./bits";

const META: Record<AchievementCategory, { label: string; short: string; icon: LucideIcon }> = {
  league_title: { label: "League titles", short: "Leagues", icon: Trophy },
  champions_league: { label: "Champions League", short: "UCL", icon: Star },
  domestic_cup: { label: "Domestic cups", short: "Cups", icon: Medal },
  international_trophy: { label: "International trophies", short: "Intl. trophies", icon: Globe2 },
  individual_award: { label: "Individual awards", short: "Awards", icon: Award },
  golden_boot: { label: "Golden Boot", short: "Golden Boot", icon: Footprints },
  ballon_dor: { label: "Ballon d'Or", short: "Ballon d'Or", icon: Crown },
  player_of_the_season: { label: "Player of the Season", short: "POTS", icon: Star },
  national_team: { label: "National team", short: "National", icon: Flag },
  record: { label: "Verified records", short: "Records", icon: ScrollText },
};

const monogram = (t: string) =>
  t
    .split(/\s+/)
    .filter(Boolean)
    .map((w) => w[0])
    .slice(0, 3)
    .join("")
    .toUpperCase();

/** Team marker. Club crests are trademarked and not bundled, so this is a neutral monogram. */
function Mono({ team }: { team: string }) {
  return (
    <span
      title={team}
      className="flex h-6 min-w-6 items-center justify-center rounded-full border border-warn/40 bg-warn/10 px-1.5 text-[10px] font-semibold tracking-tight text-warn"
    >
      {monogram(team)}
    </span>
  );
}

function SummaryStat({ icon: Icon, value, label }: { icon: LucideIcon; value: string; label: string }) {
  return (
    <div className="flex items-center gap-3 px-4 py-1 first:pl-0">
      <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-warn/30 bg-warn/10 text-warn">
        <Icon className="h-5 w-5" aria-hidden strokeWidth={1.7} />
      </span>
      <div>
        <p className="tabular text-xl font-semibold leading-none text-mist-100">{value}</p>
        <p className="mt-1 text-[11px] font-medium text-mist-400">{label}</p>
      </div>
    </div>
  );
}

export function TrophyCabinet({ playerId }: { playerId: number }) {
  const [showAll, setShowAll] = useState(false);
  const q = useQuery({ queryKey: ["achievements", playerId], queryFn: () => api.achievements(playerId) });
  const d = q.data;
  const items: AchievementItem[] = d?.items ?? [];
  const categories = d?.categories ?? [];
  const wonCategories = categories.filter((c) => c.count != null && c.count > 0);
  const emptyCategories = categories.filter((c) => c.count == null || c.count === 0);

  const total = items.reduce((a, it) => a + it.count, 0);
  const seasons = [...new Set(items.map((i) => i.season).filter((s): s is string => !!s))].sort();
  const teams = new Set(items.map((i) => i.team).filter(Boolean));
  const sortedItems = [...items].sort((a, b) => (b.season ?? "").localeCompare(a.season ?? "") || a.title.localeCompare(b.title));
  const visibleItems = showAll ? sortedItems : sortedItems.slice(0, 8);

  return (
    <Card className="overflow-hidden">
      <CardHeader
        title="Trophy cabinet"
        subtitle="Titles, awards and records, only where a source states them"
        action={
          d && (
            <Badge tone={d.available ? "warn" : "neutral"}>
              {d.available ? `${wonCategories.length} categories` : "No dataset"}
            </Badge>
          )
        }
      />
      {q.isLoading ? (
        <CardBody className="space-y-4">
          <Skeleton className="h-20 w-full rounded-xl" />
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
            {Array.from({ length: 10 }).map((_, i) => (
              <Skeleton key={i} className="h-24 w-full rounded-xl" />
            ))}
          </div>
        </CardBody>
      ) : q.isError ? (
        <ErrorState error={q.error} onRetry={() => void q.refetch()} />
      ) : !d?.available ? (
        <CardBody className="space-y-5">
          {/* Sleek, honest empty hero */}
          <div className="relative overflow-hidden rounded-2xl border border-ink-700/70 bg-gradient-to-br from-ink-800/60 via-ink-900/40 to-warn/[0.04] p-5 sm:flex sm:items-center sm:justify-between sm:gap-6">
            <div className="flex items-start gap-4">
              <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl border border-ink-600/80 bg-ink-850 text-mist-400 shadow-card">
                <Trophy className="h-5 w-5" aria-hidden strokeWidth={1.6} />
              </span>
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <h3 className="text-sm font-semibold text-mist-100">No achievements loaded for this player</h3>
                  <Unavailable why="Import a sourced achievements.csv file to populate trophies and awards." />
                </div>
                <p className="mt-1 max-w-2xl text-xs leading-relaxed text-mist-400">
                  Nothing is estimated, scraped silently, or filled in. All 10 honour categories below stay empty until a sourced{" "}
                  <code className="rounded bg-ink-800 px-1.5 py-0.5 font-mono text-[11px] text-mist-300">achievements.csv</code>{" "}
                  file is imported.
                </p>
              </div>
            </div>

            <div className="mt-4 flex shrink-0 items-center gap-2 rounded-xl border border-ink-700/80 bg-ink-850/90 px-3 py-2 text-[11px] text-mist-400 sm:mt-0">
              <FileSpreadsheet className="h-4 w-4 text-accent-400" aria-hidden />
              <div className="leading-tight">
                <p className="font-medium text-mist-200">Template ready</p>
                <p className="font-mono text-[10px] text-mist-500">data/templates/achievements.csv</p>
              </div>
            </div>
          </div>

          {/* Perfectly balanced 2x5 category grid (zero orphan tiles on desktop) */}
          <ul className="grid grid-cols-2 gap-2.5 sm:grid-cols-3 md:grid-cols-5" aria-label="Supported achievement categories">
            {categories.map(({ category }, i) => {
              const { label, icon: Icon } = META[category];
              return (
                <motion.li
                  key={category}
                  initial={{ opacity: 0, y: 10 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true }}
                  transition={{ duration: 0.35, delay: i * 0.025, ease: EASE }}
                  title={`${label}: Data unavailable`}
                  className="group flex flex-col items-center justify-center rounded-xl border border-dashed border-ink-700/80 bg-ink-900/35 px-3 py-4 text-center transition-colors hover:border-ink-600 hover:bg-ink-800/45"
                >
                  <span className="flex h-10 w-10 items-center justify-center rounded-full border border-ink-700/70 bg-ink-850/90 text-mist-500 transition-colors group-hover:text-mist-300">
                    <Icon className="h-4 w-4" aria-hidden strokeWidth={1.6} />
                  </span>
                  <p className="mt-2.5 text-[11px] font-medium leading-tight text-mist-300">{label}</p>
                  <p className="mt-1 font-mono text-[11px] text-mist-500">—</p>
                </motion.li>
              );
            })}
          </ul>
        </CardBody>
      ) : (
        <CardBody className="space-y-6">
          {/* Summary KPI strip */}
          <div className="grid grid-cols-2 gap-y-4 divide-ink-700/60 rounded-2xl border border-warn/25 bg-gradient-to-r from-warn/[0.08] via-ink-900/40 to-transparent p-4 sm:flex sm:flex-wrap sm:items-center sm:divide-x">
            <SummaryStat icon={Trophy} value={formatNum(total)} label={total === 1 ? "Honour recorded" : "Honours recorded"} />
            <SummaryStat
              icon={Medal}
              value={seasons.length ? `${seasons[0]}${seasons.length > 1 ? ` – ${seasons[seasons.length - 1]}` : ""}` : "Not stated"}
              label="Seasons covered"
            />
            <SummaryStat icon={Flag} value={String(teams.size)} label={teams.size === 1 ? "Team" : "Teams"} />
            <SummaryStat icon={Award} value={`${wonCategories.length} / ${categories.length}`} label="Categories recorded" />
          </div>

          {/* Won categories showcase (no giant empty boxes mixed in) */}
          <ul
            className={cn(
              "grid grid-cols-1 gap-3 sm:grid-cols-2",
              wonCategories.length >= 4 ? "lg:grid-cols-4" : wonCategories.length === 3 ? "lg:grid-cols-3" : "lg:grid-cols-2",
            )}
          >
            {wonCategories.map(({ category, count }, i) => {
              const { label, icon: Icon } = META[category];
              const rows = items.filter((it) => it.category === category);
              const years = [...new Set(rows.map((r) => r.season).filter((y): y is string => !!y))].sort();
              const tms = [...new Set(rows.map((r) => r.team).filter((t): t is string => !!t))];
              return (
                <motion.li
                  key={category}
                  initial={{ opacity: 0, y: 14 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true }}
                  transition={{ duration: 0.42, delay: (i % 4) * 0.05, ease: EASE }}
                  whileHover={{ y: -3 }}
                  className="relative flex flex-col overflow-hidden rounded-2xl border border-warn/35 bg-gradient-to-b from-warn/[0.09] via-ink-850/90 to-ink-850/40 p-4 shadow-[0_10px_30px_-18px_rgb(var(--warn)/0.55)]"
                >
                  <div className="flex items-start justify-between gap-2">
                    <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-mist-300">{label}</p>
                    <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-warn/30 bg-warn/10 text-warn">
                      <Icon className="h-4 w-4" aria-hidden strokeWidth={1.6} />
                    </span>
                  </div>
                  <div className="mt-3 flex items-baseline gap-2">
                    <p className="tabular text-4xl font-semibold leading-none text-warn">
                      <CountUp value={count ?? 0} format={formatNum} />
                    </p>
                    <span className="text-[11px] font-medium uppercase tracking-[0.14em] text-mist-400">
                      {count === 1 ? "Title" : "Titles"}
                    </span>
                  </div>
                  {years.length > 0 && (
                    <p className="mt-2.5 text-xs leading-relaxed text-mist-300">
                      {years.slice(-4).join(" · ")}
                      {years.length > 4 ? ` (+${years.length - 4})` : ""}
                    </p>
                  )}
                  {tms.length > 0 && (
                    <div className="mt-auto flex flex-wrap gap-1.5 pt-3">
                      {tms.slice(0, 5).map((t) => (
                        <Mono key={t} team={t} />
                      ))}
                    </div>
                  )}
                </motion.li>
              );
            })}
          </ul>

          {/* Compact strip for categories with no sourced row */}
          {emptyCategories.length > 0 && (
            <div className="flex flex-wrap items-center gap-2 rounded-xl border border-ink-700/60 bg-ink-900/35 px-3.5 py-2.5 text-[11px] text-mist-400">
              <span className="font-medium text-mist-500">No sourced record:</span>
              {emptyCategories.map(({ category }) => (
                <span key={category} className="rounded-md border border-ink-700/70 bg-ink-850/70 px-2 py-0.5 text-mist-400">
                  {META[category].short}
                </span>
              ))}
            </div>
          )}

          {/* Verified honours list */}
          {sortedItems.length > 0 && (
            <div>
              <div className="mb-3 flex items-center gap-3">
                <h3 className="text-xs font-semibold uppercase tracking-[0.16em] text-mist-300">
                  Sourced honours ({sortedItems.length})
                </h3>
                <span className="h-px flex-1 bg-ink-700/70" aria-hidden />
                {sortedItems.length > 8 && (
                  <button
                    type="button"
                    onClick={() => setShowAll((s) => !s)}
                    className="text-xs font-medium text-accent-400 hover:text-accent-300"
                  >
                    {showAll ? "Show less" : `Show all ${sortedItems.length}`}
                  </button>
                )}
              </div>
              <ul className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
                {visibleItems.map((it) => {
                  const Icon = META[it.category].icon;
                  return (
                    <li
                      key={it.id}
                      className="flex flex-col overflow-hidden rounded-xl border border-ink-700/70 bg-ink-900/40 transition-colors hover:border-warn/35"
                    >
                      <div className="flex items-center gap-2.5 border-b border-ink-700/50 bg-warn/[0.06] px-3.5 py-2.5">
                        <Icon className="h-4 w-4 shrink-0 text-warn" strokeWidth={1.6} aria-hidden />
                        <p className="truncate text-[11px] font-semibold uppercase tracking-wide text-warn">
                          {[it.team, it.season].filter(Boolean).join(" · ") || META[it.category].short}
                        </p>
                      </div>
                      <div className="flex flex-1 flex-col p-3.5">
                        <p className="text-sm font-medium text-mist-100">
                          {it.title}
                          {it.count > 1 && <span className="ml-1.5 font-mono text-xs text-warn">×{it.count}</span>}
                        </p>
                        {it.detail && <p className="mt-1 text-xs text-mist-400">{it.detail}</p>}
                        <p className="mt-auto pt-2.5 text-[10px] text-mist-500">
                          {it.referenceUrl ? (
                            <a
                              href={it.referenceUrl}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="inline-flex items-center gap-1 underline underline-offset-2 hover:text-accent-300"
                            >
                              {it.source ?? "Source"} <ExternalLink className="h-2.5 w-2.5" aria-hidden />
                            </a>
                          ) : (
                            it.source ?? "Source not named"
                          )}{" "}
                          · checked {it.asOf}
                        </p>
                      </div>
                    </li>
                  );
                })}
              </ul>
            </div>
          )}

          <SourceNote sources={d.sources} lastUpdated={d.lastUpdated} />
        </CardBody>
      )}
    </Card>
  );
}
