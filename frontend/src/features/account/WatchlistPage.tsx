import { useState, type FormEvent } from "react";
import { Link, Navigate } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bookmark, Trash2, X } from "lucide-react";
import { IS_DEMO } from "@/api/client";
import { logout, useUser } from "@/api/session";
import { workspace, type WatchlistSummary } from "@/api/workspace";
import { ConfirmDialog } from "@/components/ConfirmDialog";
import { PageHeader } from "@/components/PageHeader";
import { PlayerAvatar } from "@/components/PlayerBits";
import { Button, Card, CardBody, CardHeader, EmptyState, ErrorState, Skeleton, TextInput } from "@/design-system";
import { formatEur } from "@/lib/format";

export default function WatchlistPage() {
  const user = useUser();
  const qc = useQueryClient();
  const [name, setName] = useState("");
  const [selected, setSelected] = useState<number | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);

  const lists = useQuery({ queryKey: ["watchlists"], queryFn: workspace.list, enabled: !!user });
  const activeId = selected ?? lists.data?.[0]?.id ?? null;
  const detail = useQuery({ queryKey: ["watchlist", activeId], queryFn: () => workspace.get(activeId!), enabled: !!user && activeId !== null });
  const refresh = () => {
    void qc.invalidateQueries({ queryKey: ["watchlists"] });
    void qc.invalidateQueries({ queryKey: ["watchlist"] });
  };
  const create = useMutation({ mutationFn: workspace.create, onSuccess: (w) => { setName(""); setSelected(w.id); refresh(); } });
  const del = useMutation({
    mutationFn: workspace.remove,
    onSuccess: (_r, id) => {
      // Drop the deleted list's cached detail first so nothing tries to re-fetch it (it would 404).
      qc.removeQueries({ queryKey: ["watchlist", id] });
      qc.setQueryData<WatchlistSummary[]>(["watchlists"], (old) => old?.filter((w) => w.id !== id));
      setSelected(null);
      void qc.invalidateQueries({ queryKey: ["watchlists"] });
    },
  });
  const drop = useMutation({ mutationFn: ({ id, pid }: { id: number; pid: number }) => workspace.removeItem(id, pid), onSuccess: refresh });

  if (IS_DEMO) {
    return (
      <>
        <PageHeader title="Watchlists" />
        <Card><EmptyState icon={<Bookmark className="h-5 w-5" aria-hidden />} title="Watchlists need the backend" description="The browser-only demo has no accounts. Run the API with VITE_API_MODE=live." /></Card>
      </>
    );
  }
  if (!user) return <Navigate to="/login" replace />;

  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (name.trim()) create.mutate(name.trim());
  };

  return (
    <>
      <PageHeader title="Watchlists" description={`Signed in as ${user.displayName}.`} actions={<Button variant="secondary" size="sm" onClick={() => void logout()}>Sign out</Button>} />
      <div className="grid gap-5 lg:grid-cols-[280px_1fr]">
        <Card>
          <CardHeader title="Your lists" />
          <CardBody className="space-y-3">
            <form onSubmit={submit} className="flex gap-2">
              <TextInput value={name} onChange={(e) => setName(e.target.value)} placeholder="New watchlist name" maxLength={80} aria-label="New watchlist name" />
              <Button type="submit" size="sm" loading={create.isPending}>Add</Button>
            </form>
            {create.error && <p role="alert" className="text-xs text-down">{create.error.message}</p>}
            {lists.isLoading ? <Skeleton className="h-16 w-full" /> : lists.error ? <ErrorState error={lists.error} onRetry={() => void lists.refetch()} /> : (
              <ul className="space-y-1">
                {lists.data?.map((w) => (
                  <li key={w.id}>
                    <button type="button" onClick={() => setSelected(w.id)} aria-current={w.id === activeId} className={`flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-sm ${w.id === activeId ? "bg-accent-500/10 text-accent-300" : "text-mist-300 hover:bg-ink-800"}`}>
                      <span className="truncate">{w.name}</span>
                      <span className="tabular text-xs text-mist-400">{w.itemCount}</span>
                    </button>
                  </li>
                ))}
                {lists.data?.length === 0 && <li className="px-1 text-xs text-mist-400">No watchlists yet. Create one above, then add players from their profile.</li>}
              </ul>
            )}
          </CardBody>
        </Card>

        <Card>
          <CardHeader
            title={detail.data?.name ?? "Players"}
            action={activeId !== null && (
              <Button variant="ghost" size="sm" icon={<Trash2 className="h-3.5 w-3.5" aria-hidden />} onClick={() => setConfirmDelete(true)}>Delete list</Button>
            )}
          />
          {activeId === null ? (
            <EmptyState icon={<Bookmark className="h-5 w-5" aria-hidden />} title="Nothing selected" description="Create a watchlist to start tracking players." />
          ) : detail.isLoading ? (
            <CardBody><Skeleton className="h-24 w-full" /></CardBody>
          ) : detail.error ? (
            <ErrorState error={detail.error} onRetry={() => void detail.refetch()} />
          ) : detail.data!.items.length === 0 ? (
            <EmptyState icon={<Bookmark className="h-5 w-5" aria-hidden />} title="This list is empty" description="Open a player's profile and use “Add to watchlist”." action={<Link className="text-sm text-accent-400 underline" to="/players">Browse players</Link>} />
          ) : (
            <ul className="divide-y divide-ink-700/50">
              {detail.data!.items.map(({ player: p, note }) => (
                <li key={p.id} className="flex items-center gap-3 px-5 py-2.5">
                  <PlayerAvatar name={p.name} src={p.imageUrl} size="sm" />
                  <Link to={`/players/${p.id}`} className="min-w-0 flex-1">
                    <span className="block truncate text-sm font-medium text-mist-100">{p.name}</span>
                    <span className="block truncate text-xs text-mist-400">{p.position} · {p.club} · {p.age}{note ? ` · ${note}` : ""}</span>
                  </Link>
                  <span className="tabular text-sm text-mist-100">{formatEur(p.currentValue)}</span>
                  <button type="button" aria-label={`Remove ${p.name}`} onClick={() => drop.mutate({ id: activeId, pid: p.id })} className="rounded p-1.5 text-mist-400 hover:bg-ink-800 hover:text-mist-100"><X className="h-4 w-4" aria-hidden /></button>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
      <ConfirmDialog
        open={confirmDelete}
        title="Delete this watchlist?"
        body={`“${detail.data?.name ?? "This list"}” and its saved players will be removed. This cannot be undone.`}
        confirmLabel="Delete list"
        danger
        onCancel={() => setConfirmDelete(false)}
        onConfirm={() => { setConfirmDelete(false); if (activeId !== null) del.mutate(activeId); }}
      />
    </>
  );
}
