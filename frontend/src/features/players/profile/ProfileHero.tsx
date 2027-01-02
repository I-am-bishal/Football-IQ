import type { ReactNode } from "react";
import { motion, useReducedMotion } from "framer-motion";
import {
  Banknote,
  Cake,
  CalendarClock,
  Footprints,
  Globe2,
  History,
  Percent,
  Ruler,
  Shield,
  Sparkles,
  TrendingDown,
  TrendingUp,
} from "lucide-react";
import { Badge, ChangeBadge, DataLabelBadge } from "@/design-system";
import { PlayerPhoto } from "@/components/PlayerPhoto";
import { CountUp } from "@/components/fx/CountUp";
import { flagEmoji } from "@/lib/countries";
import { cn } from "@/lib/cn";
import { formatDate, formatEur } from "@/lib/format";
import { EASE } from "@/lib/motion";
import type { PlayerDetail, Valuation } from "@/types";
import { Unavailable } from "./bits";

/** Smooth inline SVG sparkline built from real recorded valuations (no dummy points). */
function ValueSparkline({ valuations }: { valuations: Valuation[] }) {
  if (valuations.length < 2) {
    return (
      <div className="flex h-12 w-full items-center justify-center rounded-xl border border-dashed border-ink-600/50 bg-ink-950/30 px-3 text-[11px] text-mist-500">
        Mini-chart needs 2+ valuations
      </div>
    );
  }
  const sorted = [...valuations].sort((a, b) => a.date.localeCompare(b.date));
  const vals = sorted.map((v) => v.value);
  const min = Math.min(...vals);
  const max = Math.max(...vals);
  const span = max - min || 1;
  const W = 220;
  const H = 52;
  const padX = 6;
  const padY = 8;

  const pts = sorted.map((v, i) => ({
    x: padX + (i / (sorted.length - 1)) * (W - padX * 2),
    y: H - padY - ((v.value - min) / span) * (H - padY * 2),
    v: v.value,
  }));

  const line = pts.map((p, i) => `${i === 0 ? "M" : "L"}${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ");
  const area = `${line} L${pts[pts.length - 1].x.toFixed(1)},${H} L${pts[0].x.toFixed(1)},${H} Z`;
  const last = pts[pts.length - 1];
  const rising = last.v >= pts[0].v;

  return (
    <div className="relative w-full" aria-label={`Market value trend from ${formatEur(sorted[0].value)} to ${formatEur(last.v)}`}>
      <svg viewBox={`0 0 ${W} ${H}`} className="h-14 w-full overflow-visible" role="img" aria-hidden>
        <defs>
          <linearGradient id="heroSparkStroke" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor="#10b981" />
            <stop offset="100%" stopColor="#3b82f6" />
          </linearGradient>
          <linearGradient id="heroSparkFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={rising ? "#10b981" : "#60a5fa"} stopOpacity="0.32" />
            <stop offset="100%" stopColor={rising ? "#10b981" : "#60a5fa"} stopOpacity="0" />
          </linearGradient>
        </defs>
        <path d={area} fill="url(#heroSparkFill)" />
        <path d={line} fill="none" stroke="url(#heroSparkStroke)" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
        <circle cx={last.x} cy={last.y} r="5.5" fill="#34d399" opacity="0.24" />
        <circle cx={last.x} cy={last.y} r="3" fill="#34d399" stroke="#0b1220" strokeWidth="1.5" />
      </svg>
      <div className="mt-0.5 flex justify-between text-[10px] font-medium text-mist-500">
        <span>{sorted[0].date.slice(0, 4)}</span>
        <span>Peak {formatEur(max)}</span>
        <span>{sorted[sorted.length - 1].date.slice(0, 4)}</span>
      </div>
    </div>
  );
}

interface InfoCardProps {
  icon: ReactNode;
  label: string;
  value: ReactNode;
  hint?: string;
  tone?: "default" | "accent" | "info" | "up" | "down";
}

function InfoCard({ icon, label, value, hint, tone = "default" }: InfoCardProps) {
  return (
    <div
      className={cn(
        "group relative flex flex-col justify-between overflow-hidden rounded-2xl border bg-ink-850/65 p-3.5 backdrop-blur-md transition-all duration-200 hover:-translate-y-0.5 hover:shadow-card",
        tone === "accent" && "border-accent-500/35 bg-gradient-to-br from-accent-500/[0.08] to-ink-850/60",
        tone === "info" && "border-info/30 bg-gradient-to-br from-info/[0.07] to-ink-850/60",
        tone === "up" && "border-up/30 bg-gradient-to-br from-up/[0.07] to-ink-850/60",
        tone === "down" && "border-down/30 bg-gradient-to-br from-down/[0.07] to-ink-850/60",
        tone === "default" && "border-ink-700/70 hover:border-ink-500/80",
      )}
    >
      <div className="flex items-center justify-between gap-2">
        <span className="text-[10px] font-semibold uppercase tracking-[0.12em] text-mist-400">{label}</span>
        <span
          className={cn(
            "flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border transition-colors",
            tone === "accent" && "border-accent-500/30 bg-accent-500/10 text-accent-300",
            tone === "info" && "border-info/30 bg-info/10 text-info",
            tone === "up" && "border-up/30 bg-up/10 text-up",
            tone === "down" && "border-down/30 bg-down/10 text-down",
            tone === "default" && "border-ink-700/80 bg-ink-800/80 text-mist-300 group-hover:text-accent-300",
          )}
        >
          {icon}
        </span>
      </div>
      <div className="mt-2.5 min-w-0 truncate text-sm font-semibold text-mist-100 sm:text-[15px]">{value}</div>
      {hint && <p className="mt-0.5 truncate text-[11px] text-mist-500">{hint}</p>}
    </div>
  );
}

/** Cinematic scouting profile hero: portrait, identity pills, live valuation card + sparkline, 6 info cards, actions. */
export function ProfileHero({ p, actions }: { p: PlayerDetail; actions: ReactNode }) {
  const reduced = useReducedMotion();
  const flag = flagEmoji(p.nationality);

  const parts = p.name.trim().split(/\s+/);
  const last = parts.length > 1 ? parts.slice(1).join(" ") : parts[0];
  const first = parts.length > 1 ? parts[0] : "";

  const sortedVals = [...p.valuations].sort((a, b) => a.date.localeCompare(b.date));
  const previousVal = sortedVals.length >= 2 ? sortedVals[sortedVals.length - 2] : null;
  const pctChange =
    p.valueChange12m != null
      ? p.valueChange12m
      : previousVal && previousVal.value > 0
        ? (p.currentValue - previousVal.value) / previousVal.value
        : null;
  const changeLabel = p.valueChange12m != null ? "12-month change" : previousVal ? "vs prior valuation" : "Not enough history";
  const isUp = pctChange != null && pctChange > 0.005;
  const isDown = pctChange != null && pctChange < -0.005;

  const footText = p.foot ? p.foot.slice(0, 1).toUpperCase() + p.foot.slice(1) : null;

  return (
    <section aria-labelledby="player-name" className="relative overflow-hidden rounded-3xl border border-ink-700/80 bg-ink-900/80 shadow-card backdrop-blur-xl">
      {/* Subtle player-themed stadium gradient & floodlight orbs */}
      <div
        aria-hidden
        className="pointer-events-none absolute inset-0 bg-gradient-to-br from-accent-500/[0.08] via-transparent to-info/[0.09]"
      />
      <div
        aria-hidden
        className="pointer-events-none absolute -left-24 -top-24 h-72 w-72 rounded-full bg-accent-500/15 blur-[96px]"
      />
      <div
        aria-hidden
        className="pointer-events-none absolute -bottom-24 right-0 h-72 w-72 rounded-full bg-info/12 blur-[96px]"
      />
      {/* Faint tactical pitch watermark lines */}
      <div
        aria-hidden
        className="pointer-events-none absolute inset-y-0 right-0 hidden w-1/2 opacity-[0.06] lg:block"
        style={{
          backgroundImage:
            "radial-gradient(circle at 80% 50%, transparent 0 90px, #34d399 90px 91px, transparent 91px), linear-gradient(to right, transparent 49.5%, #60a5fa 49.5% 50%, transparent 50%)",
        }}
      />
      {/* Giant broadcast shirt-number watermark (only when source provides a shirt number) */}
      {p.shirtNumber != null && (
        <span
          aria-hidden
          className="pointer-events-none absolute -top-6 left-4 select-none text-[140px] font-black leading-none tracking-tighter text-mist-100/[0.04] sm:left-8 sm:text-[200px]"
        >
          {p.shirtNumber}
        </span>
      )}

      {/* Main Hero Grid */}
      <div className="relative grid gap-6 p-5 sm:p-7 lg:grid-cols-[minmax(0,1fr)_310px] lg:items-center">
        {/* Left: Portrait + Identity */}
        <div className="flex flex-col gap-5 sm:flex-row sm:items-center sm:gap-6">
          <motion.div
            initial={reduced ? false : { opacity: 0, scale: 1.08, filter: "blur(8px)" }}
            animate={{ opacity: 1, scale: 1, filter: "blur(0px)" }}
            transition={{ duration: 0.7, ease: EASE }}
            className="relative shrink-0 self-start sm:self-center"
          >
            {/* Emerald -> Electric Blue glowing portrait ring */}
            <div className="rounded-[26px] bg-gradient-to-br from-accent-400 via-info/70 to-accent-600/40 p-[2px] shadow-[0_14px_40px_-14px_rgba(16,185,129,0.55)]">
              <PlayerPhoto
                name={p.name}
                src={p.imageUrl}
                eager
                className="h-28 w-28 rounded-[24px] bg-ink-900 sm:h-36 sm:w-36"
              />
            </div>
            {p.shirtNumber != null && (
              <span
                title={`Shirt number #${p.shirtNumber}`}
                className="tabular absolute -bottom-2 -right-2 flex h-9 min-w-9 items-center justify-center rounded-xl border border-accent-400/50 bg-ink-950/95 px-2 text-sm font-bold text-accent-300 shadow-lg"
              >
                #{p.shirtNumber}
              </span>
            )}
          </motion.div>

          <div className="min-w-0 flex-1 space-y-3">
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone="accent">{p.position}</Badge>
              <DataLabelBadge label={p.dataLabel} />
              {p.shirtNumber != null && (
                <Badge>#{p.shirtNumber}</Badge>
              )}
            </div>

            <div>
              {first && (
                <p className="text-lg font-medium leading-tight tracking-wide text-mist-300 sm:text-xl">
                  {first}
                </p>
              )}
              <h1
                id="player-name"
                className="text-3xl font-extrabold leading-[1.05] tracking-tight text-mist-100 sm:text-5xl"
              >
                {last}
              </h1>
              {p.nickname && (
                <p className="mt-1 text-sm italic text-mist-400">“{p.nickname}”</p>
              )}
              {p.fullName && p.fullName !== p.name && (
                <p className="mt-1 truncate text-xs text-mist-500">{p.fullName}</p>
              )}
            </div>

            {/* Club, League & Flag badges */}
            <div className="flex flex-wrap items-center gap-2 pt-0.5">
              <span className="inline-flex items-center gap-1.5 rounded-xl border border-ink-600/80 bg-ink-850/90 px-3 py-1.5 text-xs font-semibold text-mist-100">
                <Shield className="h-3.5 w-3.5 text-info" aria-hidden />
                {p.club}
              </span>
              <span className="inline-flex items-center gap-1.5 rounded-xl border border-ink-600/80 bg-ink-850/90 px-3 py-1.5 text-xs font-medium text-mist-300">
                <Globe2 className="h-3.5 w-3.5 text-accent-400" aria-hidden />
                {p.league}
              </span>
              <span className="inline-flex items-center gap-1.5 rounded-xl border border-ink-600/80 bg-ink-850/90 px-3 py-1.5 text-xs font-medium text-mist-200">
                {flag && <span className="text-sm leading-none" aria-hidden>{flag}</span>}
                {p.nationality}
              </span>
            </div>

            {/* Compact Physical Attribute Pills */}
            <div className="flex flex-wrap items-center gap-x-4 gap-y-1.5 pt-1 text-xs text-mist-300">
              <span className="inline-flex items-center gap-1.5">
                <Cake className="h-3.5 w-3.5 text-mist-500" aria-hidden />
                <strong className="tabular font-semibold text-mist-100">{p.age}</strong> yrs
              </span>
              <span className="inline-flex items-center gap-1.5">
                <Ruler className="h-3.5 w-3.5 text-mist-500" aria-hidden />
                {p.heightCm != null ? (
                  <>
                    <strong className="tabular font-semibold text-mist-100">{p.heightCm}</strong> cm
                  </>
                ) : (
                  <Unavailable why="Height not provided in source" />
                )}
              </span>
              <span className="inline-flex items-center gap-1.5">
                <Footprints className="h-3.5 w-3.5 text-mist-500" aria-hidden />
                {footText ? (
                  <>
                    <strong className="font-semibold text-mist-100">{footText}</strong> foot
                  </>
                ) : (
                  <Unavailable why="Preferred foot not provided in source" />
                )}
              </span>
            </div>
          </div>
        </div>

        {/* Right: Featured Market Value + Mini Sparkline Card */}
        <div className="relative overflow-hidden rounded-2xl border border-accent-500/30 bg-ink-950/55 p-4 shadow-[0_12px_36px_-16px_rgba(16,185,129,0.45)] backdrop-blur-md">
          <div className="flex items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-[0.14em] text-accent-300">
              <Sparkles className="h-3 w-3" aria-hidden />
              Market value
            </span>
            <ChangeBadge ratio={pctChange} />
          </div>

          <div className="mt-2 flex items-baseline gap-2">
            <p className="tabular bg-gradient-to-r from-accent-300 via-accent-400 to-info bg-clip-text text-3xl font-extrabold tracking-tight text-transparent sm:text-[34px]">
              <CountUp value={p.currentValue} format={formatEur} />
            </p>
          </div>
          <p className="mt-0.5 text-[11px] text-mist-400">
            Recorded {formatDate(p.valuationDate)}
          </p>

          <div className="mt-3 border-t border-ink-700/60 pt-2.5">
            <ValueSparkline valuations={p.valuations} />
          </div>
        </div>
      </div>

      {/* 6 Separated Player Information Cards */}
      <div className="relative border-t border-ink-700/60 bg-ink-950/30 p-4 sm:p-6">
        <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
          <InfoCard
            icon={<Cake className="h-3.5 w-3.5" aria-hidden />}
            label="Date of birth"
            value={p.dateOfBirth ? formatDate(p.dateOfBirth) : <Unavailable />}
            hint={`Age ${p.age}`}
          />
          <InfoCard
            icon={<CalendarClock className="h-3.5 w-3.5" aria-hidden />}
            label="Contract expiry"
            value={p.contractExpires ? formatDate(p.contractExpires) : <Unavailable />}
            hint={p.contractExpires ? "Listed contract end" : "Not stated in source"}
            tone="info"
          />
          <InfoCard
            icon={<Banknote className="h-3.5 w-3.5" aria-hidden />}
            label="Current value"
            value={<span className="tabular"><CountUp value={p.currentValue} format={formatEur} /></span>}
            hint={formatDate(p.valuationDate)}
            tone="accent"
          />
          <InfoCard
            icon={<History className="h-3.5 w-3.5" aria-hidden />}
            label="Previous value"
            value={previousVal ? <span className="tabular">{formatEur(previousVal.value)}</span> : <Unavailable why="Only one valuation recorded" />}
            hint={previousVal ? formatDate(previousVal.date) : "No earlier snapshot"}
          />
          <InfoCard
            icon={
              isDown ? (
                <TrendingDown className="h-3.5 w-3.5" aria-hidden />
              ) : isUp ? (
                <TrendingUp className="h-3.5 w-3.5" aria-hidden />
              ) : (
                <Percent className="h-3.5 w-3.5" aria-hidden />
              )
            }
            label="Value change"
            value={<ChangeBadge ratio={pctChange} />}
            hint={changeLabel}
            tone={isUp ? "up" : isDown ? "down" : "default"}
          />
          <InfoCard
            icon={<Shield className="h-3.5 w-3.5" aria-hidden />}
            label="Club & league"
            value={p.club}
            hint={p.league}
            tone="info"
          />
        </div>

        {/* Action Buttons Bar */}
        <div className="mt-4 flex flex-col gap-3 border-t border-ink-700/50 pt-4 sm:flex-row sm:items-center sm:justify-between">
          <p className="text-[11px] text-mist-500">
            All figures above are recorded values from documented sources — never model estimates.
          </p>
          <div className="flex flex-wrap items-center gap-2.5">{actions}</div>
        </div>
      </div>
    </section>
  );
}
