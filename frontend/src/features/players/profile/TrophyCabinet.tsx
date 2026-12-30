import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { Award, Crown, Flag, Footprints, Globe2, Medal, ScrollText, Star, Trophy, type LucideIcon } from "lucide-react";
import { api } from "@/api/client";
import { CountUp } from "@/components/fx/CountUp";
import { Card, CardBody, CardHeader, ErrorState, Skeleton } from "@/design-system";
import { formatNum } from "@/lib/format";
import { cn } from "@/lib/cn";
import type { AchievementCategory } from "@/types";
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

export function TrophyCabinet({ playerId }: { playerId: number }) {
  const q = useQuery({ queryKey: ["achievements", playerId], queryFn: () => api.achievements(playerId) });
  const d = q.data;
  return (
    <Card>
      <CardHeader title="Trophy cabinet" subtitle="Titles, awards and records, only where a source states them" />
      {q.isLoading ? (
        <CardBody><Skeleton className="h-40 w-full" /></CardBody>
      ) : q.isError ? (
        <ErrorState error={q.error} onRetry={() => void q.refetch()} />
      ) : (
        <CardBody className="space-y-6">
          {!d?.available && (
            <p className="rounded-xl border border-ink-600/40 bg-ink-900/40 px-4 py-3 text-sm text-mist-400">
              No achievements dataset is loaded for this player. Nothing is estimated or filled in: every tile below stays “Data unavailable” until a sourced file is imported.
            </p>
          )}
          <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
            {(d?.categories ?? []).map(({ category, count }, i) => {
              const { label, icon: Icon } = META[category];
              const won = count != null && count > 0;
              return (
                <motion.li
                  key={category}
                  initial={{ opacity: 0, y: 16, scale: 0.95 }}
                  whileInView={{ opacity: 1, y: 0, scale: 1 }}
                  viewport={{ once: true }}
                  transition={{ duration: 0.45, delay: i * 0.05 }}
                  whileHover={won ? { y: -4 } : undefined}
                  className={cn("glass relative rounded-2xl p-4 text-center", won && "shadow-glow")}
                >
                  <span className={cn("mx-auto mb-2 flex h-11 w-11 items-center justify-center rounded-full border", won ? "border-warn/40 bg-warn/10 text-warn" : "border-ink-600/50 bg-ink-800/50 text-mist-500")}>
                    <Icon className="h-5 w-5" aria-hidden />
                  </span>
                  <p className="tabular text-2xl font-semibold text-mist-100 [&_span]:text-[11px]">{count == null ? <Unavailable /> : <CountUp value={count} format={formatNum} />}</p>
                  <p className="mt-0.5 text-[11px] font-medium text-mist-400">{label}</p>
                  {won && <span aria-hidden className="absolute inset-x-6 -bottom-px h-px bg-gradient-to-r from-transparent via-warn/70 to-transparent" />}
                </motion.li>
              );
            })}
          </ul>

          {d?.available && (
            <div className="space-y-4">
              {d.categories.filter((c) => c.count != null).map(({ category }) => (
                <div key={category}>
                  <h3 className="mb-1.5 text-sm font-medium text-mist-100">{META[category].label}</h3>
                  <ul className="divide-y divide-ink-600/25 rounded-xl border border-ink-600/30">
                    {d.items.filter((it) => it.category === category).map((it) => (
                      <li key={it.id} className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-0.5 px-4 py-2.5 text-sm">
                        <span className="font-medium text-mist-100">{it.count > 1 ? `${it.count}× ` : ""}{it.title}</span>
                        <span className="text-xs text-mist-400">
                          {[it.season, it.team].filter(Boolean).join(" · ") || "Season not stated"}
                          {" · "}
                          {it.referenceUrl ? <a href={it.referenceUrl} target="_blank" rel="noopener noreferrer" className="underline decoration-ink-500 underline-offset-2 hover:text-accent-300">{it.source ?? "source"}</a> : it.source ?? "source not named"}
                          {" · checked "}{it.asOf}
                        </span>
                        {it.detail && <span className="w-full text-xs text-mist-500">{it.detail}</span>}
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          )}
          {d && <SourceNote sources={d.sources} lastUpdated={d.lastUpdated} />}
        </CardBody>
      )}
    </Card>
  );
}
