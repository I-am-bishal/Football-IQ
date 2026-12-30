import { useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bookmark } from "lucide-react";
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
    onSuccess: (_r, v) => { setDone(v.name); void qc.invalidateQueries({ queryKey: ["watchlists"] }); void qc.invalidateQueries({ queryKey: ["watchlist"] }); },
  });
  if (IS_DEMO) return null;
  const cls = "inline-flex items-center gap-2 rounded-lg border border-ink-600 px-3.5 py-2 text-sm font-medium text-mist-100 transition-colors hover:bg-ink-700";
  if (!user) return <Link to="/login" className={cls}><Bookmark className="h-4 w-4" aria-hidden /> Sign in to save</Link>;
  if (lists.data?.length === 0) return <Link to="/watchlists" className={cls}><Bookmark className="h-4 w-4" aria-hidden /> Create a watchlist first</Link>;
  return (
    <span className="inline-flex flex-col gap-1">
      <select
        aria-label="Add to watchlist"
        value=""
        disabled={add.isPending || !lists.data}
        onChange={(e) => { const w = lists.data?.find((x) => x.id === Number(e.target.value)); if (w) add.mutate({ id: w.id, name: w.name }); }}
        className="h-[38px] rounded-xl border border-ink-600/80 bg-ink-900/60 px-3 text-sm font-medium text-mist-100 backdrop-blur transition-colors hover:bg-ink-700"
      >
        <option value="">Add to watchlist…</option>
        {lists.data?.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}
      </select>
      {done && <span role="status" className="text-xs text-accent-400">Added to {done}</span>}
      {add.error && <span role="alert" className="text-xs text-down">{add.error.message}</span>}
    </span>
  );
}
