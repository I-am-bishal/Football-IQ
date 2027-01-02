import { useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bookmark, Check } from "lucide-react";
import { IS_DEMO } from "@/api/client";
import { useUser } from "@/api/session";
import { workspace } from "@/api/workspace";

/** “Add to watchlist” for the player profile. Hidden in demo mode (no accounts); a sign-in link when logged out. */
export function WatchlistButton({ playerId }: { playerId: number }) {
  const user = useUser();
  const qc = useQueryClient();
  const [done, setDone] = useState<string | null>(null);
  const lists = useQuery({ queryKey: ["watchlists"], queryFn: workspace.list, enabled: !!user });
  const add = useMutation({
    mutationFn: ({ id }: { id: number; name: string }) => workspace.add(id, playerId),
    onSuccess: (_r, v) => {
      setDone(v.name);
      void qc.invalidateQueries({ queryKey: ["watchlists"] });
      void qc.invalidateQueries({ queryKey: ["watchlist"] });
    },
  });
  if (IS_DEMO) return null;

  const baseCls =
    "inline-flex h-10 items-center justify-center gap-2 rounded-xl border border-ink-600/80 bg-ink-850/85 px-4 text-sm font-medium text-mist-100 backdrop-blur-md transition-all duration-200 hover:-translate-y-0.5 hover:border-info/50 hover:bg-ink-800 hover:shadow-[0_8px_24px_-12px_rgba(96,165,250,0.45)] active:translate-y-0";

  if (!user) {
    return (
      <Link to="/login" className={baseCls}>
        <Bookmark className="h-4 w-4 text-info" aria-hidden />
        Sign in to Save
      </Link>
    );
  }
  if (lists.data?.length === 0) {
    return (
      <Link to="/watchlists" className={baseCls}>
        <Bookmark className="h-4 w-4 text-info" aria-hidden />
        Create a watchlist
      </Link>
    );
  }
  return (
    <span className="inline-flex flex-col gap-1">
      <div className="relative inline-flex items-center">
        <Bookmark className="pointer-events-none absolute left-3 h-4 w-4 text-info" aria-hidden />
        <select
          aria-label="Add to watchlist"
          value=""
          disabled={add.isPending || !lists.data}
          onChange={(e) => {
            const w = lists.data?.find((x) => x.id === Number(e.target.value));
            if (w) add.mutate({ id: w.id, name: w.name });
          }}
          className="h-10 cursor-pointer rounded-xl border border-ink-600/80 bg-ink-850/85 pl-9 pr-4 text-sm font-medium text-mist-100 backdrop-blur-md transition-all duration-200 hover:border-info/50 hover:bg-ink-800 focus:border-accent-400 focus:outline-none disabled:opacity-50"
        >
          <option value="">Save to watchlist…</option>
          {lists.data?.map((w) => (
            <option key={w.id} value={w.id}>
              {w.name}
            </option>
          ))}
        </select>
      </div>
      {done && (
        <span role="status" className="inline-flex items-center gap-1 text-xs text-accent-400">
          <Check className="h-3 w-3" aria-hidden /> Added to {done}
        </span>
      )}
      {add.error && (
        <span role="alert" className="text-xs text-down">
          {add.error.message}
        </span>
      )}
    </span>
  );
}
