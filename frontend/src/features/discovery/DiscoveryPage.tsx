import { useState } from "react";
import { Link } from "react-router-dom";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { ChevronLeft, ChevronRight, Radar } from "lucide-react";
import { api } from "@/api/client";
import { DemoModelNotice } from "@/components/ModelNotice";
import { PageHeader } from "@/components/PageHeader";
import { PlayerAvatar } from "@/components/PlayerBits";
import { Badge, Button, Card, CardBody, EmptyState, ErrorState, Field, Select, Skeleton, TextInput } from "@/design-system";
import { formatEur } from "@/lib/format";
import type { DiscoveryQuery, DiscoveryRow, PositionGroup } from "@/types";

const PAGE_SIZE = 15;
const signed = (x: number) => `${x >= 0 ? "+" : "−"}${Math.abs(x * 100).toFixed(0)}%`;

function RangeBar({ row }: { row: DiscoveryRow }) {
  const lo = Math.min(row.lowEur, row.recordedEur);
  const hi = Math.max(row.highEur, row.recordedEur);
  const pos = (v: number) => `${((v - lo) / (hi - lo || 1)) * 100}%`;
  return (
    <div className="relative h-1.5 w-28 rounded bg-ink-800" role="img" aria-label={`Model range ${formatEur(row.lowEur)} to ${formatEur(row.highEur)}, recorded ${formatEur(row.recordedEur)}`}>
      <div className="absolute top-0 h-full rounded bg-accent-400/40" style={{ left: pos(row.lowEur), width: `calc(${pos(row.highEur)} - ${pos(row.lowEur)})` }} />
      <div className="absolute -top-0.5 h-2.5 w-0.5 bg-accent-400" style={{ left: pos(row.estimateEur) }} />
      <div className="absolute -top-0.5 h-2.5 w-0.5 bg-mist-100" style={{ left: pos(row.recordedEur) }} />
    </div>
  );
}

export default function DiscoveryPage() {
  const [q, setQ] = useState<DiscoveryQuery>({ direction: "under", page: 1, pageSize: PAGE_SIZE, minMinutes: 900 });
  const set = (patch: Partial<DiscoveryQuery>) => setQ((p) => ({ ...p, ...patch, page: 1 }));
  const res = useQuery({ queryKey: ["discovery", q], queryFn: () => api.discovery(q), placeholderData: keepPreviousData });
  const d = res.data;
  const pages = d ? Math.max(1, Math.ceil(d.total / PAGE_SIZE)) : 1;
  const num = (v: string) => (v === "" || Number.isNaN(Number(v)) ? undefined : Number(v));

  return (
    <>
      <PageHeader
        title="Valuation gaps"
        description="Players whose recorded value differs most from what a stats-only model suggests. A lead to investigate, not a verdict."
      />
      <Card className="mb-4">
        <CardBody className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
          <Field label="Direction">
            <Select value={q.direction} onChange={(e) => set({ direction: e.target.value as "under" | "over" })}>
              <option value="under">Undervalued</option>
              <option value="over">Overvalued</option>
            </Select>
          </Field>
          <Field label="Position">
            <Select value={q.position ?? ""} onChange={(e) => set({ position: (e.target.value || undefined) as PositionGroup | undefined })}>
              <option value="">Any</option>
              <option value="GK">Goalkeeper</option>
              <option value="DEF">Defender</option>
              <option value="MID">Midfielder</option>
              <option value="FWD">Forward</option>
            </Select>
          </Field>
          <Field label="Max age">
            <TextInput inputMode="numeric" placeholder="any" value={q.ageMax ?? ""} onChange={(e) => set({ ageMax: num(e.target.value) })} />
          </Field>
          <Field label="Max value (€m)">
            <TextInput inputMode="decimal" placeholder="any" value={q.valueMax ? q.valueMax / 1e6 : ""} onChange={(e) => { const v = num(e.target.value); set({ valueMax: v === undefined ? undefined : v * 1e6 }); }} />
          </Field>
          <Field label="Min minutes last season">
            <TextInput inputMode="numeric" value={q.minMinutes ?? ""} onChange={(e) => set({ minMinutes: num(e.target.value) })} />
          </Field>
          <label className="flex items-end gap-2 pb-2 text-xs text-mist-300">
            <input type="checkbox" checked={!!q.onlyOutsideInterval} onChange={(e) => set({ onlyOutsideInterval: e.target.checked })} className="h-4 w-4 accent-accent-500" />
            Only where the recorded value is outside the model’s 80% range
          </label>
        </CardBody>
      </Card>

      {res.isLoading && <Skeleton className="h-72 w-full" />}
      {res.isError && <ErrorState error={res.error} onRetry={() => void res.refetch()} />}
      {d && !d.available && (
        <EmptyState icon={<Radar className="h-5 w-5" aria-hidden />} title="No valuation model available" description={d.caveats[0] ?? "Train a model to use this page."} />
      )}
      {d?.available && (
        <div className="space-y-3">
          <DemoModelNotice show={d.trainedOnDemoData} />
          <Card>
            {d.rows.length === 0 ? (
              <EmptyState title="No players match these filters" description="Loosen a filter, or lower the minimum minutes." />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full min-w-[760px] text-left text-sm">
                  <thead className="border-b border-ink-700/60 text-xs text-mist-400">
                    <tr>
                      <th className="px-5 py-3 font-medium">Player</th>
                      <th className="px-3 py-3 text-right font-medium">Recorded</th>
                      <th className="px-3 py-3 text-right font-medium">Model estimate</th>
                      <th className="px-3 py-3 font-medium">80% range</th>
                      <th className="px-3 py-3 text-right font-medium" title="ln(estimate / recorded)">Score</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-ink-700/50">
                    {d.rows.map((r) => (
                      <tr key={r.player.id} className="transition-colors hover:bg-ink-700/30">
                        <td className="px-5 py-2.5">
                          <Link to={`/players/${r.player.id}`} className="flex items-center gap-3">
                            <PlayerAvatar name={r.player.name} src={r.player.imageUrl} size="sm" />
                            <span>
                              <span className="block font-medium text-mist-100">{r.player.name}</span>
                              <span className="block text-xs text-mist-400">{r.player.position} · {r.player.club} · {r.player.age}</span>
                            </span>
                          </Link>
                        </td>
                        <td className="tabular px-3 text-right text-mist-100">{formatEur(r.recordedEur)}</td>
                        <td className="tabular px-3 text-right">
                          <span className="text-mist-100">{formatEur(r.estimateEur)}</span>
                          <span className={`ml-2 text-xs ${r.gapPct >= 0 ? "text-up" : "text-down"}`}>{signed(r.gapPct)}</span>
                        </td>
                        <td className="px-3">
                          <div className="flex items-center gap-2">
                            <RangeBar row={r} />
                            {r.outsideInterval && <Badge tone="accent" title="The recorded value is outside the model's 80% range">outside</Badge>}
                          </div>
                        </td>
                        <td className="tabular px-3 text-right text-mist-300">{r.ves.toFixed(2)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
          <div className="flex items-center justify-between text-xs text-mist-400">
            <span>{d.total} matching players{d.asOf ? ` · estimates as of ${d.asOf}` : ""}</span>
            <div className="flex items-center gap-2">
              <Button size="sm" disabled={q.page <= 1} onClick={() => setQ((p) => ({ ...p, page: p.page - 1 }))} icon={<ChevronLeft className="h-4 w-4" aria-hidden />} aria-label="Previous page" />
              <span>Page {q.page} of {pages}</span>
              <Button size="sm" disabled={q.page >= pages} onClick={() => setQ((p) => ({ ...p, page: p.page + 1 }))} icon={<ChevronRight className="h-4 w-4" aria-hidden />} aria-label="Next page" />
            </div>
          </div>
          <details className="text-xs text-mist-400">
            <summary className="cursor-pointer">How the score works, and what it cannot tell you</summary>
            <p className="mt-2 max-w-3xl">{d.method}</p>
            <ul className="mt-2 list-disc space-y-1 pl-4">{d.caveats.map((c) => <li key={c}>{c}</li>)}</ul>
            <p className="mt-2">Markers: green = model estimate, white = recorded value.</p>
          </details>
        </div>
      )}
    </>
  );
}
