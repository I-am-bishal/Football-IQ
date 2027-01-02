import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { Award, Crown, Flag, Footprints, Globe2, Medal, ScrollText, Star, Trophy, type LucideIcon } from "lucide-react";
import { api } from "@/api/client";
import { CountUp } from "@/components/fx/CountUp";
import { Card, CardBody, CardHeader, ErrorState, Skeleton } from "@/design-system";
import { cn } from "@/lib/cn";
import { formatNum } from "@/lib/format";
import { EASE } from "@/lib/motion";
import type { AchievementCategory, AchievementItem } from "@/types";
import { SourceNote, Unavailable } from "./bits";

const META: Record<AchievementCategory, { label: string; icon: LucideIcon }> = {
  league_title: { label: "League titles", icon: Trophy },
  champions_league: { label: "Champions League", icon: Star },
  domestic_cup: { label: "Domestic cups", icon: Medal },
  international_trophy: { label: "International trophies", icon: Globe2 },
  individual_award: { label: "Individual awards", icon: Award },
  golden_boot: { label: "Golden Boot", icon: Footprints },
  ballon_dor: { label: "Ballon d'Or", icon: Crown },
  player_of_the_season: { label: "Player of the Season", icon: Star },
  national_team: { label: "National team", icon: Flag },
  record: { label: "Verified records", icon: ScrollText },
};

const monogram = (t: string) => t.split(/\s+/).map((w) => w[0]).slice(0, 3).join("").toUpperCase();

/** Team marker. Club crests are trademarked and not bundled, so this is a neutral monogram. */
function Mono({ team }: { team: string }) {
  return <span title={team} className="flex h-7 min-w-7 items-center justify-center rounded-full border border-warn/40 bg-ink-900/70 px-1.5 text-[10px] font-semibold text-warn">{monogram(team)}</span>;
}

function Stat({ icon: Icon, value, label }: { icon: LucideIcon; value: string; label: string }) {
  return (
    <div className="flex items-center gap-3 px-4 first:pl-0">
      <Icon className="h-7 w-7 text-warn" aria-hidden />
      <div>
        <p className="tabular text-xl font-semibold leading-none text-mist-100">{value}</p>
        <p className="mt-1 text-[11px] text-mist-400">{label}</p>
      </div>
    </div>
  );
}

export function TrophyCabinet({ playerId }: { playerId: number }) {
  const q = useQuery({ queryKey: ["achievements", playerId], queryFn: () => api.achievements(playerId) });
  const d = q.data;
  const items: AchievementItem[] = d?.items ?? [];
  const total = items.reduce((a, it) => a + it.count, 0);
  const seasons = [...new Set(items.map((i) => i.season).filter((s): s is string => !!s))].sort();
  const teams = new Set(items.map((i) => i.team).filter(Boolean));
  const titleItems = items.filter((i) => i.season).slice(0, 7);

  return (
    <Card>
      <CardHeader title="Trophy cabinet" subtitle="Titles, awards and records, only where a source states them" />
      {q.isLoading ? (
        <CardBody><Skeleton className="h-40 w-full" /></CardBody>
      ) : q.isError ? (
        <ErrorState error={q.error} onRetry={() => void q.refetch()} />
      ) : (
        <CardBody className="space-y-6">
          {d?.available ? (
            <div className="flex flex-wrap items-center gap-y-3 divide-x divide-warn/20 rounded-2xl border border-warn/20 bg-ink-950/30 p-4">
              <Stat icon={Trophy} value={formatNum(total)} label="Honours recorded" />
              <Stat icon={Medal} value={seasons.length ? `${seasons[0]}${seasons.length > 1 ? ` to ${seasons[seasons.length - 1]}` : ""}` : "Not stated"} label="Seasons covered" />
              <Stat icon={Flag} value={String(teams.size)} label="Teams" />
            </div>
          ) : (
            <p className="rounded-xl border border-ink-600/40 bg-ink-900/40 px-4 py-3 text-sm text-mist-400">
              No achievements dataset is loaded for this player. Nothing is estimated or filled in: every tile below stays “Data unavailable” until a sourced file is imported.
            </p>
          )}

          <ul className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {(d?.categories ?? []).map(({ category, count }, i) => {
              const { label, icon: Icon } = META[category];
              const won = count != null && count > 0;
              const rows = items.filter((it) => it.category === category);
              const years = [...new Set(rows.map((r) => r.season).filter(Boolean))];
              const tms = [...new Set(rows.map((r) => r.team).filter((t): t is string => !!t))];
              return (
                <motion.li
                  key={category}
                  initial={{ opacity: 0, y: 18 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true }}
                  transition={{ duration: 0.5, delay: (i % 4) * 0.06, ease: EASE }}
                  whileHover={won ? { y: -4 } : undefined}
                  className={cn("relative overflow-hidden rounded-xl border p-4", won ? "border-warn/35 bg-gradient-to-b from-warn/[0.07] to-transparent shadow-[0_0_40px_-18px_rgb(var(--warn)/0.7)]" : "border-ink-600/40 bg-ink-900/30")}
                >
                  <p className="text-center text-[11px] font-semibold uppercase tracking-[0.14em] text-mist-300">{label}</p>
                  <div className="mt-3 flex items-center gap-4">
                    <span className={cn("flex h-20 w-20 shrink-0 items-center justify-center rounded-full", won ? "bg-warn/10 text-warn shadow-[inset_0_0_24px_rgb(var(--warn)/0.25)]" : "bg-ink-800/60 text-mist-500")}>
                      <Icon className="h-10 w-10" aria-hidden strokeWidth={1.4} />
                    </span>
                    <div className="min-w-0">
                      {count == null ? (
                        <Unavailable why="No sourced row for this category" />
                      ) : (
                        <>
                          <p className="tabular text-4xl font-light leading-none text-warn"><CountUp value={count} format={formatNum} /></p>
                          <p className="mt-1 text-[11px] uppercase tracking-[0.18em] text-mist-400">{count === 1 ? "Title" : "Titles"}</p>
                        </>
                      )}
                      {years.length > 0 && <p className="mt-2 text-xs text-mist-300">{years.slice(0, 4).join(" · ")}{years.length > 4 ? " …" : ""}</p>}
                    </div>
                  </div>
                  {tms.length > 0 && <div className="mt-3 flex flex-wrap gap-1.5">{tms.slice(0, 5).map((t) => <Mono key={t} team={t} />)}</div>}
                </motion.li>
              );
            })}
          </ul>

          {titleItems.length > 0 && (
            <div>
              <h3 className="mb-3 flex items-center gap-3 text-xs font-semibold uppercase tracking-[0.18em] text-mist-300">
                Historic triumphs <span className="h-px flex-1 bg-warn/20" aria-hidden />
              </h3>
              <ul className="flex gap-3 overflow-x-auto pb-2 [scrollbar-width:thin]">
                {titleItems.map((it) => {
                  const Icon = META[it.category].icon;
                  return (
                    <li key={it.id} className="w-44 shrink-0 overflow-hidden rounded-xl border border-warn/25 bg-ink-900/40">
                      <div className="flex h-24 items-center justify-center bg-gradient-to-br from-warn/15 via-ink-800 to-ink-900 text-warn"><Icon className="h-9 w-9" strokeWidth={1.3} aria-hidden /></div>
                      <div className="space-y-1 p-3">
                        <p className="text-[11px] font-semibold uppercase tracking-wide text-warn">{[it.team, it.season].filter(Boolean).join(" ")}</p>
                        <p className="text-sm font-medium text-mist-100">{it.title}</p>
                        {it.detail && <p className="text-xs text-mist-400">{it.detail}</p>}
                        <p className="pt-1 text-[10px] text-mist-500">
                          {it.referenceUrl ? <a href={it.referenceUrl} target="_blank" rel="noopener noreferrer" className="underline underline-offset-2 hover:text-accent-300">{it.source ?? "source"}</a> : (it.source ?? "source not named")} · checked {it.asOf}
                        </p>
                      </div>
                    </li>
                  );
                })}
              </ul>
            </div>
          )}
          {d && <SourceNote sources={d.sources} lastUpdated={d.lastUpdated} />}
        </CardBody>
      )}
    </Card>
  );
}
