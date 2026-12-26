import type { ReactNode } from "react";
import { TrendingDown, TrendingUp, Minus } from "lucide-react";
import { cn } from "@/lib/cn";
import { formatPct } from "@/lib/format";
import type { DataLabel } from "@/types";

type Tone = "neutral" | "accent" | "warn" | "info";

const tones: Record<Tone, string> = {
  neutral: "border-ink-600/80 bg-ink-800/70 text-mist-300",
  accent: "border-accent-400/40 bg-accent-500/10 text-accent-300 shadow-[0_0_16px_-6px_rgba(198,255,61,0.42)]",
  warn: "border-warn/35 bg-warn/10 text-warn",
  info: "border-info/35 bg-info/10 text-info",
};

export function Badge({ tone = "neutral", children, title }: { tone?: Tone; children: ReactNode; title?: string }) {
  return (
    <span
      title={title}
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-medium backdrop-blur-sm transition-colors",
        tones[tone],
      )}
    >
      {children}
    </span>
  );
}

const LABELS: Record<DataLabel, { text: string; tone: Tone; hint: string; dot: string }> = {
  DEMO: {
    text: "Demo data",
    tone: "warn",
    hint: "Synthetic, fictional data used to exercise the interface. Not real.",
    dot: "bg-warn",
  },
  HISTORICAL_DATASET: {
    text: "Historical dataset",
    tone: "info",
    hint: "Imported from a documented historical dataset.",
    dot: "bg-info",
  },
  VERIFIED_API: {
    text: "Verified API",
    tone: "accent",
    hint: "Retrieved from a documented data provider API.",
    dot: "bg-accent-400",
  },
  AI_ESTIMATE: {
    text: "AI estimate",
    tone: "accent",
    hint: "A model estimate, not a verified valuation.",
    dot: "bg-accent-400",
  },
};

/** Provenance badge: every data point on screen should be traceable to one of these. */
export function DataLabelBadge({ label }: { label: DataLabel }) {
  const l = LABELS[label];
  return (
    <Badge tone={l.tone} title={l.hint}>
      <span className={cn("h-1.5 w-1.5 rounded-full", l.dot)} aria-hidden />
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
        "tabular inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-semibold",
        flat && "bg-ink-800/60 text-mist-400",
        !flat && ratio > 0 && "bg-up/10 text-up",
        !flat && ratio < 0 && "bg-down/10 text-down",
      )}
    >
      <Icon className="h-3 w-3" aria-hidden />
      {formatPct(ratio)}
    </span>
  );
}
