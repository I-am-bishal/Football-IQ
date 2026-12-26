import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { FlaskConical } from "lucide-react";
import { api } from "@/api/client";
import { DemoModelNotice } from "@/components/ModelNotice";
import { PageHeader } from "@/components/PageHeader";
import { Button, Card, CardBody, CardHeader, DataLabelBadge, ErrorState, Field, Select, TextInput } from "@/design-system";
import { formatEur } from "@/lib/format";
import type { CustomPredictionInput, PositionGroup } from "@/types";

type Raw = Record<string, string>;
const RATES: [keyof CustomPredictionInput, string][] = [
  ["goalsP90", "Goals per 90"], ["assistsP90", "Assists per 90"], ["xgP90", "xG per 90"], ["xaP90", "xA per 90"],
  ["keyPassesP90", "Key passes per 90"], ["tacklesP90", "Tackles per 90"], ["interceptionsP90", "Interceptions per 90"],
];

function toInput(raw: Raw): CustomPredictionInput {
  const n = (k: string) => (raw[k] === undefined || raw[k].trim() === "" ? undefined : Number(raw[k]));
  const out: Record<string, unknown> = { age: Number(raw.age), positionGroup: raw.positionGroup as PositionGroup };
  for (const k of ["minutes", "passPct", ...RATES.map(([k]) => k as string)]) { const v = n(k); if (v !== undefined && !Number.isNaN(v)) out[k] = v; }
  return out as unknown as CustomPredictionInput;
}

export default function LabPage() {
  const [raw, setRaw] = useState<Raw>({ age: "22", positionGroup: "FWD" });
  const set = (k: string, v: string) => setRaw((r) => ({ ...r, [k]: v }));
  const m = useMutation({ mutationFn: () => api.customPrediction(toInput(raw)) });
  const ageOk = Number(raw.age) >= 14 && Number(raw.age) <= 45;
  const r = m.data;
  const factorMax = Math.max(...(r?.factors.map((f) => Math.abs(Math.log(f.effect))) ?? [0.01]), 0.01);

  return (
    <>
      <PageHeader
        eyebrow="Simulation Engine"
        title="What-if lab"
        description="Describe a hypothetical player and see what the stats-only model estimates. Nothing here is recorded data. Leave a field blank if it is unknown: blank means unknown, not zero."
      />
      <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
        <Card>
          <CardHeader title="Hypothetical player" />
          <CardBody>
            <form className="grid gap-3 sm:grid-cols-2" onSubmit={(e) => { e.preventDefault(); if (ageOk) m.mutate(); }}>
              <Field label="Age (14–45)"><TextInput inputMode="decimal" value={raw.age ?? ""} onChange={(e) => set("age", e.target.value)} aria-invalid={!ageOk} /></Field>
              <Field label="Position group">
                <Select value={raw.positionGroup} onChange={(e) => set("positionGroup", e.target.value)}>
                  <option value="GK">Goalkeeper</option><option value="DEF">Defender</option><option value="MID">Midfielder</option><option value="FWD">Forward</option>
                </Select>
              </Field>
              <Field label="Minutes last season"><TextInput inputMode="numeric" value={raw.minutes ?? ""} onChange={(e) => set("minutes", e.target.value)} /></Field>
              <Field label="Pass completion %"><TextInput inputMode="decimal" value={raw.passPct ?? ""} onChange={(e) => set("passPct", e.target.value)} /></Field>
              {RATES.map(([k, label]) => (
                <Field key={k} label={label}><TextInput inputMode="decimal" value={raw[k] ?? ""} onChange={(e) => set(k, e.target.value)} /></Field>
              ))}
              <div className="sm:col-span-2">
                <Button type="submit" variant="primary" loading={m.isPending} disabled={!ageOk} icon={<FlaskConical className="h-4 w-4" aria-hidden />}>Estimate</Button>
                {!ageOk && <span className="ml-3 text-xs text-warn">Age must be between 14 and 45.</span>}
              </div>
            </form>
          </CardBody>
        </Card>
        <Card variant="glow">
          <CardHeader title="Estimate" subtitle="Hypothetical input, model output" action={<DataLabelBadge label="AI_ESTIMATE" />} />
          <CardBody className="space-y-4">
            {m.isError && <ErrorState error={m.error} />}
            {!r && !m.isError && <p className="text-sm text-mist-400">Fill in the form and press Estimate.</p>}
            {r && (
              <>
                <DemoModelNotice show={r.trainedOnDemoData} />
                <div>
                  <div className="text-3xl font-semibold tabular-nums text-mist-100">{formatEur(r.estimateEur)}</div>
                  <p className="mt-1 text-xs text-mist-400">{Math.round(r.intervalLevel * 100)}% range {formatEur(r.lowEur)} – {formatEur(r.highEur)}</p>
                </div>
                <ul className="space-y-2" aria-label="Main factors">
                  {r.factors.map((f) => {
                    const up = f.effect >= 1;
                    return (
                      <li key={f.feature} className="text-xs">
                        <div className="flex justify-between text-mist-300"><span>{f.label}{!f.known && <span className="text-mist-500"> (unknown)</span>}</span><span className={up ? "text-up" : "text-warn"}>{up ? "+" : "−"}{Math.abs((f.effect - 1) * 100).toFixed(0)}%</span></div>
                        <div className="relative mt-1 h-1.5 rounded bg-ink-800" aria-hidden>
                          <div className="absolute left-1/2 top-0 h-full w-px bg-mist-500/50" />
                          <div className={`absolute top-0 h-full rounded ${up ? "bg-accent-400" : "bg-warn"}`} style={up ? { left: "50%", width: `${(Math.abs(Math.log(f.effect)) / factorMax) * 50}%` } : { right: "50%", width: `${(Math.abs(Math.log(f.effect)) / factorMax) * 50}%` }} />
                        </div>
                      </li>
                    );
                  })}
                </ul>
                <ul className="list-disc space-y-1 pl-4 text-[11px] text-mist-500">{r.assumptions.map((a) => <li key={a}>{a}</li>)}</ul>
                <p className="text-[11px] text-mist-500">Model <code>{r.modelVersion}</code>. An estimate is not a verified valuation.</p>
              </>
            )}
          </CardBody>
        </Card>
      </div>
    </>
  );
}
