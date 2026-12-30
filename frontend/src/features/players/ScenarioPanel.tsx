import { useQuery } from "@tanstack/react-query";
import { api } from "@/api/client";
import { DemoModelNotice } from "@/components/ModelNotice";
import { Card, CardBody, CardHeader, ErrorState, Skeleton } from "@/design-system";
import { formatEur } from "@/lib/format";

/** What-if grid: age 0–3 years ahead × per-90 output −20% / unchanged / +20%. A sensitivity analysis, never a forecast. */
export function ScenarioPanel({ playerId }: { playerId: number }) {
  const q = useQuery({ queryKey: ["scenarios", playerId], queryFn: () => api.scenarios(playerId) });
  if (q.isLoading) return <Card><CardHeader title="What-if scenarios" /><CardBody><Skeleton className="h-32 w-full" /></CardBody></Card>;
  if (q.isError) return <Card><CardHeader title="What-if scenarios" /><ErrorState error={q.error} onRetry={() => void q.refetch()} /></Card>;
  const d = q.data!;
  if (!d.available) return null; // nothing to show without a model: the estimate panel already explains that
  const cell = (y: number, c: number) => d.cells.find((x) => x.yearsAhead === y && x.performanceChange === c)!;
  const base = d.baselineEur ?? 1;
  const tint = (v: number) => {
    const r = Math.max(-0.6, Math.min(0.6, v / base - 1));
    return r >= 0 ? `rgba(52,211,153,${(r / 0.6) * 0.28})` : `rgba(251,191,36,${(-r / 0.6) * 0.28})`;
  };
  return (
    <Card>
      <CardHeader title="What-if scenarios" subtitle="Stats-only model · sensitivity analysis, not a forecast" />
      <CardBody className="space-y-3">
        <DemoModelNotice show={d.trainedOnDemoData} />
        <div className="overflow-x-auto">
          <table className="w-full min-w-[420px] text-xs">
            <thead className="text-mist-400">
              <tr><th className="py-2 text-left font-medium">Years ahead</th>{d.performanceChanges.map((c) => <th key={c} className="py-2 text-right font-medium">{c === 0 ? "Output unchanged" : `Output ${c > 0 ? "+" : "−"}${Math.abs(c * 100)}%`}</th>)}</tr>
            </thead>
            <tbody>
              {d.years.map((y) => (
                <tr key={y} className="border-t border-ink-700/50">
                  <td className="py-2 text-mist-300">{y === 0 ? "Now" : `+${y}`} <span className="text-mist-500">(age {cell(y, 0).age.toFixed(1)})</span></td>
                  {d.performanceChanges.map((c) => {
                    const x = cell(y, c);
                    return <td key={c} className="tabular px-2 py-2 text-right text-mist-100" style={{ background: tint(x.estimateEur) }} title={`80% range ${formatEur(x.lowEur)} – ${formatEur(x.highEur)}`}>{formatEur(x.estimateEur)}</td>;
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <details className="text-[11px] text-mist-500">
          <summary className="cursor-pointer text-mist-400">Method and caveats</summary>
          <p className="mt-1">{d.method}</p>
          <ul className="mt-1 list-disc space-y-1 pl-4">{d.caveats.map((c) => <li key={c}>{c}</li>)}</ul>
        </details>
      </CardBody>
    </Card>
  );
}
