import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api } from "@/api/client";
import { PlayerAvatar } from "@/components/PlayerBits";
import { Skeleton } from "@/design-system";
import { formatEur } from "@/lib/format";
import { cn } from "@/lib/cn";

/** Ranked list in the league of this player: highest RECORDED market values (not goals, which need match data). */
export function LeagueValueBoard({ leagueId, league, currentId }: { leagueId: number; league: string; currentId: number }) {
  const q = useQuery({ queryKey: ["league-board", leagueId], queryFn: () => api.searchPlayers({ leagueId, sort: "currentValue", dir: "desc", pageSize: 10 }), staleTime: 5 * 60_000 });
  return (
    <div className="glass rounded-2xl p-4">
      <h3 className="text-sm font-medium text-mist-100">{league}: highest recorded values</h3>
      {q.isLoading ? (
        <Skeleton className="mt-3 h-48 w-full" />
      ) : q.isError || !q.data?.items.length ? (
        <p className="mt-3 text-sm text-mist-500">Data unavailable</p>
      ) : (
        <ol className="mt-3 space-y-1">
          {q.data.items.map((r, i) => (
            <li key={r.id}>
              <Link to={`/players/${r.id}`} className={cn("flex items-center gap-3 rounded-lg px-2 py-1.5 text-sm transition-colors hover:bg-ink-700/50", r.id === currentId ? "bg-accent-500/10 text-accent-300" : "text-mist-300")}>
                <span className="tabular w-5 text-xs text-mist-500">{i + 1}.</span>
                <PlayerAvatar name={r.name} src={r.imageUrl} size="sm" />
                <span className="min-w-0 flex-1 truncate font-medium">{r.name}</span>
                <span className="tabular text-xs font-semibold text-mist-100">{formatEur(r.currentValue)}</span>
              </Link>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}
