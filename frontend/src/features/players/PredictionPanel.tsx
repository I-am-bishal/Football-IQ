import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Brain, FlaskConical } from "lucide-react";
import { api } from "@/api/client";
import { Card, CardBody, CardHeader, DataLabelBadge, EmptyState, ErrorState, Skeleton } from "@/design-system";
import { formatDate, formatEur } from "@/lib/format";
import type { ModelEstimate, PredictionFactor } from "@/types";

const pct = (x: number, digits = 0) => `${(x * 100).toFixed(digits)}%`;
const signed = (x: number) => `${x >= 0 ? "+" : "−"}${Math.abs(x * 100).toFixed(0)}%`;

function factorValue(f: PredictionFactor): string {
  if (!f.known || f.value === null) return "unknown: typical value used";
  if (typeof f.value === "string") return f.value;
  if (f.feature.startsWith("log_lag")) return formatEur(f.value);
  return String(Math.round(f.value * 100) / 100);
}

function FactorBars({ factors }: { factors: PredictionFactor[] }) {
  const max = Math.max(...factors.map((f) => Math.abs(Math.log(f.effect))), 0.01);
  return (
    <ul className="space-y-2" aria-label="Main factors behind the estimate">
      {factors.map((f) => {
        const w = (Math.abs(Math.log(f.effect)) / max) * 50;
        const up = f.effect >= 1;
        return (
          <li key={f.feature} className="text-xs">
            <div className="flex justify-between gap-2 text-mist-300">
              <span>
                {f.label} <span className="text-mist-500">({factorValue(f)})</span>
              </span>
              <span className={up ? "text-accent-400" : "text-warn"}>{signed(f.effect - 1)}</span>
            </div>
            <div className="relative mt-1 h-1.5 rounded bg-ink-800" aria-hidden>
              <div className="absolute left-1/2 top-0 h-full w-px bg-mist-500/50" />
              <div
                className={`absolute top-0 h-full rounded ${up ? "bg-accent-400" : "bg-warn"}`}
                style={up ? { left: "50%", width: `${w}%` } : { right: "50%", width: `${w}%` }}
              />
            </div>
          </li>
        );
      })}
    </ul>
  );
}

function Estimate({ e, recorded }: { e: ModelEstimate; recorded: number | null }) {
  const span = e.highEur - e.lowEur || 1;
  const lo = Math.min(e.lowEur, recorded ?? e.lowEur);
  const hi = Math.max(e.highEur, recorded ?? e.highEur);
  const pos = (v: number) => `${((v - lo) / (hi - lo || 1)) * 100}%`;
  void span;
  return (
    <div className="space-y-5">
      <div>
        <div className="flex items-baseline gap-3">
          <span className="text-3xl font-semibold tabular-nums text-mist-100">{formatEur(e.estimateEur)}</span>
          {e.gapPct !== null && (
            <span className="text-sm text-mist-300">
              {signed(e.gapPct)} vs recorded value
            </span>
          )}
        </div>
        <p className="mt-1 text-xs text-mist-400">
          {pct(e.intervalLevel)} range {formatEur(e.lowEur)} – {formatEur(e.highEur)}
          {e.asOf ? ` · as of ${formatDate(e.asOf)}` : ""}
        </p>
        <div className="relative mt-3 h-2 rounded bg-ink-800" role="img" aria-label="Estimate range compared with the recorded value">
          <div className="absolute top-0 h-full rounded bg-accent-400/40" style={{ left: pos(e.lowEur), width: `calc(${pos(e.highEur)} - ${pos(e.lowEur)})` }} />
          <div className="absolute -top-1 h-4 w-1 rounded bg-accent-400" style={{ left: pos(e.estimateEur) }} title="Model estimate" />
          {recorded !== null && <div className="absolute -top-1 h-4 w-1 rounded bg-mist-100" style={{ left: pos(recorded) }} title="Recorded value" />}
        </div>
        <p className="mt-1.5 text-[11px] text-mist-500">
          Green marker: model estimate · white marker: recorded value
          {e.recordedWithinInterval === false && " · the recorded value lies outside the model’s range"}
        </p>
      </div>

      <div>
        <h4 className="mb-2 text-xs font-medium uppercase tracking-wide text-mist-400">What moved the estimate</h4>
        <FactorBars factors={e.factors} />
        <p className="mt-2 text-[11px] text-mist-500">Describes what the model responded to, not what causes real-world value.</p>
      </div>

      <p className="text-[11px] leading-relaxed text-mist-500">
        {e.variantDescription}. Model <code>{e.modelVersion}</code>
        {e.model.testMedianAbsPctError !== null && (
          <>
            ; on a held-out later period it was typically off by {pct(e.model.testMedianAbsPctError)}
            {e.model.baselineMedianAbsPctError !== null && <> (naive baseline: {pct(e.model.baselineMedianAbsPctError)})</>}
          </>
        )}
        {e.model.intervalTestCoverage !== null && <>; the {pct(e.intervalLevel)} range actually contained {pct(e.model.intervalTestCoverage)} of recorded values there</>}.
      </p>
    </div>
  );
}

export function PredictionPanel({ playerId }: { playerId: number }) {
  const q = useQuery({ queryKey: ["prediction", playerId], queryFn: () => api.prediction(playerId) });
  const [variant, setVariant] = useState<"H" | "S">("H");

  const body = () => {
    if (q.isLoading) return <CardBody><Skeleton className="h-40 w-full" /></CardBody>;
    if (q.isError) return <ErrorState error={q.error} onRetry={() => void q.refetch()} />;
    const d = q.data!;
    if (d.estimates.length === 0) {
      return (
        <EmptyState
          icon={<Brain className="h-5 w-5" aria-hidden />}
          title="No model estimate available"
          description={d.limitations[0] ?? "No trained model has produced an estimate for this player. The recorded value elsewhere on this page is not a model output."}
        />
      );
    }
    const chosen = d.estimates.find((x) => x.variant === variant) ?? d.estimates[0];
    return (
      <CardBody className="space-y-4">
        {chosen.trainedOnDemoData && (
          <div role="note" className="flex gap-2 rounded-lg border border-warn/30 bg-warn/[0.07] p-2.5 text-xs text-warn">
            <FlaskConical className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden />
            <span>This model was trained on synthetic demo data. Its accuracy figures say nothing about real players.</span>
          </div>
        )}
        {d.estimates.length > 1 && (
          <div role="tablist" aria-label="Model variant" className="inline-flex rounded-lg border border-ink-700 p-0.5 text-xs">
            {d.estimates.map((x) => (
              <button
                key={x.variant}
                role="tab"
                aria-selected={chosen.variant === x.variant}
                onClick={() => setVariant(x.variant)}
                className={`rounded-md px-3 py-1 ${chosen.variant === x.variant ? "bg-ink-700 text-mist-100" : "text-mist-400 hover:text-mist-100"}`}
              >
                {x.variant === "H" ? "With valuation history" : "Stats only"}
              </button>
            ))}
          </div>
        )}
        <Estimate e={chosen} recorded={d.recorded?.valueEur ?? null} />
        <details className="text-[11px] text-mist-500">
          <summary className="cursor-pointer text-mist-400">Limitations</summary>
          <ul className="mt-1 list-disc space-y-1 pl-4">
            {d.limitations.map((l) => <li key={l}>{l}</li>)}
          </ul>
        </details>
      </CardBody>
    );
  };

  return (
    <Card>
      <CardHeader title="AI valuation estimate" subtitle="Model estimate vs recorded value" action={<DataLabelBadge label="AI_ESTIMATE" />} />
      {body()}
    </Card>
  );
}
