import type { ReactNode } from "react";
import { TrendingDown, TrendingUp, Minus } from "lucide-react";
import { cn } from "@/lib/cn";
import { formatPct } from "@/lib/format";
import type { DataLabel } from "@/types";

type Tone = "neutral" | "accent" | "warn" | "info";

const tones: Record<Tone, string> = {
  neutral: "border-ink-600 bg-ink-800 text-mist-300",
  accent: "border-accent-500/30 bg-accent-500/10 text-accent-300",
  warn: "border-warn/30 bg-warn/10 text-warn",
  info: "border-info/30 bg-info/10 text-info",
};

export function Badge({ tone = "neutral", children, title }: { tone?: Tone; children: ReactNode; title?: string }) {
  return (
    <span
      title={title}
      className={cn("inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-[11px] font-medium", tones[tone])}
    >
      {children}
    </span>
  );
}

const LABELS: Record<DataLabel, { text: string; tone: Tone; hint: string }> = {
  DEMO: { text: "Demo data", tone: "warn", hint: "Synthetic, fictional data used to exercise the interface. Not real." },
  HISTORICAL_DATASET: { text: "Historical dataset", tone: "info", hint: "Imported from a documented historical dataset." },
  VERIFIED_API: { text: "Verified API", tone: "accent", hint: "Retrieved from a documented data provider API." },
  AI_ESTIMATE: { text: "AI estimate", tone: "neutral", hint: "A model estimate, not a verified valuation." },
};

/** Provenance badge: every data point on screen should be traceable to one of these. */
export function DataLabelBadge({ label }: { label: DataLabel }) {
  const l = LABELS[label];
  return (
    <Badge tone={l.tone} title={l.hint}>
      {l.text}
    </Badge>
  );
}

/** Coloured percentage change with an icon, so colour is never the only signal. */
export function ChangeBadge({ ratio }: { ratio: number | null | undefined }) {
  if (ratio == null) return <span className="text-xs text-mist-500">N/A</span>;
  const flat = Math.abs(ratio) < 0.005;
  const Icon = flat ? Minus : ratio > 0 ? TrendingUp : TrendingDown;
  return (
    <span
      className={cn(
        "tabular inline-flex items-center gap-1 text-xs font-medium",
        flat ? "text-mist-400" : ratio > 0 ? "text-up" : "text-down",
      )}
    >
      <Icon className="h-3.5 w-3.5" aria-hidden />
      {formatPct(ratio)}
    </span>
  );
}
