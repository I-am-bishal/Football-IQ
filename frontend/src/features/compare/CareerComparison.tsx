import { useQueries } from "@tanstack/react-query";
import { api } from "@/api/client";
import { MultiValueChart } from "@/components/charts/Charts";
import { SERIES_COLORS } from "@/components/charts/theme";
import { Card, CardBody, CardHeader, Skeleton } from "@/design-system";
import { formatEur, formatNum } from "@/lib/format";
import { Unavailable } from "@/features/players/profile/bits";

/** Career-level comparison from loaded data only. A figure that is not recorded shows "Data unavailable", never 0. */
export function CareerComparison({ ids }: { ids: number[] }) {
  const detail = useQueries({ queries: ids.map((id) => ({ queryKey: ["player", id], queryFn: () => api.player(id) })) });
  const perf = useQueries({ queries: ids.map((id) => ({ queryKey: ["performance", id], queryFn: () => api.performance(id) })) });
  const ach = useQueries({ queries: ids.map((id) => ({ queryKey: ["achievements", id], queryFn: () => api.achievements(id) })) });

  const loading = [...detail, ...perf, ...ach].some((q) => q.isLoading);
  const failed = [...detail, ...perf, ...ach].some((q) => q.isError);

  const num = (v: number | null | undefined, f: (n: number) => string = formatNum) => (v == null ? <Unavailable /> : f(v));
  const rows: { label: string; cells: React.ReactNode[] }[] = [
    { label: "Recorded value", cells: detail.map((q) => num(q.data?.currentValue, (n) => formatEur(n))) },
    { label: "Age", cells: detail.map((q) => num(q.data?.age, String)) },
    { label: "Career goals (loaded seasons)", cells: perf.map((q) => num(q.data?.totals?.goals)) },
    { label: "Career assists (loaded seasons)", cells: perf.map((q) => num(q.data?.totals?.assists)) },
    { label: "Appearances (loaded seasons)", cells: perf.map((q) => num(q.data?.totals?.appearances)) },
    { label: "Average rating", cells: perf.map((q) => num(q.data?.totals?.averageRating, (n) => n.toFixed(2))) },
    {
      label: "Trophies and awards recorded",
      cells: ach.map((q) => {
        const cats = q.data?.categories.filter((c) => c.count != null);
        return cats && cats.length ? formatNum(cats.reduce((a, c) => a + (c.count ?? 0), 0)) : <Unavailable />;
      }),
    },
  ];

  const valueSeries = detail.map((q, i) => ({ name: q.data?.name ?? `Player ${ids[i]}`, points: (q.data?.valuations ?? []).map((v) => ({ date: v.date, value: v.value })) }));
  const anyPerf = perf.some((q) => q.data?.available);

  return (
    <Card className="overflow-hidden">
      <CardHeader title="Career comparison" subtitle="Recorded value over time, career output and achievements" />
      <CardBody className="space-y-6">
        {loading ? (
          <Skeleton className="h-72 w-full" />
        ) : failed ? (
          <p role="alert" className="text-sm text-down">Some career data could not be loaded. Try again shortly.</p>
        ) : (
          <>
            <div>
              <h3 className="mb-2 text-sm font-medium text-mist-100">Recorded value progression</h3>
              <MultiValueChart series={valueSeries} />
            </div>
            <div className="overflow-x-auto rounded-xl border border-ink-600/30">
              <table className="w-full min-w-[520px] text-sm">
                <caption className="sr-only">Career figures side by side</caption>
                <thead className="border-b border-ink-700/60 bg-ink-900/40">
                  <tr>
                    <th scope="col" className="px-4 py-3 text-left text-xs font-medium uppercase tracking-wide text-mist-400">Figure</th>
                    {detail.map((q, i) => (
                      <th key={ids[i]} scope="col" className="px-4 py-3 text-right text-xs font-medium text-mist-100">
                        <span className="inline-flex items-center gap-2">
                          <span className="h-2 w-2 rounded-full" style={{ background: SERIES_COLORS[i % SERIES_COLORS.length] }} aria-hidden />
                          {q.data?.name ?? "…"}
                        </span>
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-ink-700/40">
                  {rows.map((r) => (
                    <tr key={r.label}>
                      <th scope="row" className="px-4 py-2.5 text-left font-normal text-mist-300">{r.label}</th>
                      {r.cells.map((c, i) => <td key={ids[i]} className="tabular px-4 py-2.5 text-right text-mist-100">{c}</td>)}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {!anyPerf && <p className="text-xs text-mist-500">No match statistics are loaded for these players, so only recorded value and age can be compared.</p>}
          </>
        )}
      </CardBody>
    </Card>
  );
}
