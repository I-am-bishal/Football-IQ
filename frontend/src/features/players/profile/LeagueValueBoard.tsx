import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { Trophy } from "lucide-react";
import { api } from "@/api/client";
import { PlayerAvatar } from "@/components/PlayerBits";
import { Skeleton } from "@/design-system";
import { formatEur } from "@/lib/format";
import { cn } from "@/lib/cn";

/** Ranked list in the league of this player: highest RECORDED market values. */
export function LeagueValueBoard({ leagueId, league, currentId }: { leagueId: number; league: string; currentId: number }) {
  const q = useQuery({
    queryKey: ["league-board", leagueId],
    queryFn: () => api.searchPlayers({ leagueId, sort: "currentValue", dir: "desc", pageSize: 10 }),
    staleTime: 5 * 60_000,
  });
  return (
    <div className="glass rounded-2xl border border-ink-700/70 p-4">
      <div className="flex items-center justify-between gap-2 border-b border-ink-700/50 pb-3">
        <div className="min-w-0">
          <h3 className="truncate text-sm font-semibold text-mist-100">{league}</h3>
          <p className="text-[11px] text-mist-400">Top 10 recorded market values</p>
        </div>
        <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-xl border border-accent-500/25 bg-accent-500/10 text-accent-300">
          <Trophy className="h-4 w-4" aria-hidden />
        </span>
      </div>
      {q.isLoading ? (
        <div className="mt-3 space-y-2">
          {Array.from({ length: 6 }).map((_, i) => (
            <Skeleton key={i} className="h-9 w-full rounded-lg" />
          ))}
        </div>
      ) : q.isError || !q.data?.items.length ? (
        <p className="mt-3 text-sm text-mist-500">Data unavailable</p>
      ) : (
        <ol className="mt-3 space-y-1">
          {q.data.items.map((r, i) => {
            const active = r.id === currentId;
            return (
              <li key={r.id}>
                <Link
                  to={`/players/${r.id}`}
                  className={cn(
                    "group flex items-center gap-3 rounded-xl px-2.5 py-2 text-sm transition-all duration-150 hover:bg-ink-700/45",
                    active
                      ? "border border-accent-500/30 bg-accent-500/10 text-accent-300"
                      : "border border-transparent text-mist-300",
                  )}
                >
                  <span
                    className={cn(
                      "tabular w-5 font-mono text-[11px] font-semibold",
                      active ? "text-accent-300" : i < 3 ? "text-info" : "text-mist-500",
                    )}
                  >
                    {String(i + 1).padStart(2, "0")}
                  </span>
                  <PlayerAvatar name={r.name} src={r.imageUrl} size="sm" />
                  <span className="min-w-0 flex-1">
                    <span className={cn("block truncate font-medium", active ? "text-accent-300" : "text-mist-100 group-hover:text-accent-300")}>
                      {r.name}
                    </span>
                    <span className="block truncate text-[10px] text-mist-500">{r.club}</span>
                  </span>
                  <span className="tabular shrink-0 font-mono text-xs font-semibold text-mist-100">
                    {formatEur(r.currentValue)}
                  </span>
                </Link>
              </li>
            );
          })}
        </ol>
      )}
    </div>
  );
}
