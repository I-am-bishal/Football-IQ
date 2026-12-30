import { useQuery } from "@tanstack/react-query";
import { LineChart as LineIcon } from "lucide-react";
import { api } from "@/api/client";
import { Card, CardBody, CardHeader, EmptyState, ErrorState, Skeleton } from "@/design-system";
import { formatDate, formatEur } from "@/lib/format";
import { SourceNote, Unavailable } from "./bits";

const pct = (v: number | null | undefined) => (v == null ? null : `${v > 0 ? "+" : ""}${v.toLocaleString("en-GB", { maximumFractionDigits: 1 })}%`);

function Tile({ label, value, hint, tone }: { label: string; value: string | null; hint?: string; tone?: "up" | "down" }) {
  return (
    <div className="glass rounded-2xl p-4">
      <p className="text-[11px] font-medium uppercase tracking-wide text-mist-500">{label}</p>
      <p className={`tabular mt-1 text-xl font-semibold ${value == null ? "" : tone === "up" ? "text-up" : tone === "down" ? "text-down" : "text-mist-100"}`}>{value ?? <Unavailable />}</p>
      {hint && <p className="mt-0.5 text-[11px] text-mist-500">{hint}</p>}
    </div>
  );
}

const tone = (v: number | null | undefined) => (v == null || v === 0 ? undefined : v > 0 ? "up" : "down");

/** Descriptive statistics over recorded valuations. Not a model estimate and not a forecast. */
export function ValuationAnalysisCard({ playerId }: { playerId: number }) {
  const q = useQuery({ queryKey: ["valuation-analysis", playerId], queryFn: () => api.valuationAnalysis(playerId) });
  const d = q.data;
  return (
    <Card>
      <CardHeader title="Market valuation analysis" subtitle="Recorded valuations only, no model estimate" />
      {q.isLoading ? (
        <CardBody><Skeleton className="h-40 w-full" /></CardBody>
      ) : q.isError ? (
        <ErrorState error={q.error} onRetry={() => void q.refetch()} />
      ) : !d?.available ? (
        <EmptyState icon={<LineIcon className="h-5 w-5" aria-hidden />} title="Data unavailable" description={d?.note ?? "Fewer than two recorded valuations."} />
      ) : (
        <CardBody className="space-y-6">
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            <Tile label="Peak recorded value" value={d.peak ? formatEur(d.peak.value) : null} hint={d.peak ? formatDate(d.peak.date) : undefined} />
            <Tile label="Latest vs peak" value={pct(d.fromPeakPct)} tone={tone(d.fromPeakPct)} />
            <Tile label="Largest fall" value={pct(d.maxDrawdownPct) ?? "No fall recorded"} tone={tone(d.maxDrawdownPct)} hint={d.drawdownFrom && d.drawdownTo ? `${formatDate(d.drawdownFrom.date)} to ${formatDate(d.drawdownTo.date)}` : undefined} />
            <Tile label="Annual growth" value={pct(d.annualGrowthPct)} tone={tone(d.annualGrowthPct)} hint={d.annualGrowthPct == null ? "Needs 2+ years of history" : "Compound, first to latest"} />
            <Tile label="12 months" value={pct(d.oneYearChangePct)} tone={tone(d.oneYearChangePct)} />
            <Tile label="36 months" value={pct(d.threeYearChangePct)} tone={tone(d.threeYearChangePct)} />
            <Tile label="First recorded" value={d.first ? formatEur(d.first.value) : null} hint={d.first ? formatDate(d.first.date) : undefined} />
            <Tile label="Recorded points" value={String(d.pointCount)} />
          </div>

          {d.feeVsValue.length > 0 && (
            <div>
              <h3 className="mb-2 text-sm font-medium text-mist-100">Transfer fee vs recorded value</h3>
              <div className="overflow-x-auto rounded-xl border border-ink-600/30">
                <table className="w-full min-w-[480px] text-sm">
                  <caption className="sr-only">Fee paid compared with the nearest earlier recorded value</caption>
                  <thead className="border-b border-ink-700/60 bg-ink-900/40 text-xs uppercase tracking-wide text-mist-400">
                    <tr><th scope="col" className="px-4 py-2 text-left">Move</th><th scope="col" className="px-4 py-2 text-right">Fee</th><th scope="col" className="px-4 py-2 text-right">Recorded value</th><th scope="col" className="px-4 py-2 text-right">Fee / value</th></tr>
                  </thead>
                  <tbody className="divide-y divide-ink-700/40">
                    {d.feeVsValue.map((f) => (
                      <tr key={f.date}>
                        <td className="px-4 py-2 text-mist-300">{formatDate(f.date)} · {f.fromClub ?? "?"} → {f.toClub ?? "?"}</td>
                        <td className="tabular px-4 py-2 text-right text-mist-100">{formatEur(f.feeEur)}</td>
                        <td className="tabular px-4 py-2 text-right text-mist-100" title={`Recorded ${formatDate(f.valueDate)}`}>{formatEur(f.valueEur)}</td>
                        <td className="tabular px-4 py-2 text-right text-mist-100">{f.ratio.toFixed(2)}×</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
          <SourceNote sources={d.sources} lastUpdated={d.lastUpdated} extra={d.note} />
        </CardBody>
      )}
    </Card>
  );
}
