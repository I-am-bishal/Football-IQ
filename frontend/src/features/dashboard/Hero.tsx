import { useId } from "react";
import { Link } from "react-router-dom";
import { SplitText } from "@/components/fx/SplitText";
import { motion, useMotionValue, useSpring } from "framer-motion";
import { Bot, Radar, Users } from "lucide-react";
import { PlayerAvatar } from "@/components/PlayerBits";
import { CountUp } from "@/components/fx/CountUp";
import { ChangeBadge, DataLabelBadge, LinkButton, Skeleton } from "@/design-system";
import { formatDate, formatEur, formatNum } from "@/lib/format";
import { useRichMotion } from "@/lib/useFinePointer";
import type { DashboardData } from "@/types";

function Sparkline({ values }: { values: number[] }) {
  const gid = useId();
  if (values.length < 2) return null;
  const min = Math.min(...values);
  const max = Math.max(...values);
  const pts = values.map((v, i) => [(i / (values.length - 1)) * 200, 54 - ((v - min) / (max - min || 1)) * 46] as const);
  const line = pts.map(([x, y], i) => `${i ? "L" : "M"}${x.toFixed(1)} ${y.toFixed(1)}`).join(" ");
  return (
    <svg viewBox="0 0 200 60" className="h-14 w-full" role="img" aria-label={`Average recorded value trend, from ${formatEur(values[0])} to ${formatEur(values[values.length - 1])}`}>
      <defs>
        <linearGradient id={gid} x1="0" x2="0" y1="0" y2="1">
          <stop offset="0%" stopColor="rgb(var(--accent-500))" stopOpacity="0.35" />
          <stop offset="100%" stopColor="rgb(var(--accent-500))" stopOpacity="0" />
        </linearGradient>
      </defs>
      <path d={`${line} L200 60 L0 60 Z`} fill={`url(#${gid})`} />
      <path d={line} fill="none" stroke="rgb(var(--accent-400))" strokeWidth="2" strokeLinejoin="round" strokeLinecap="round" />
    </svg>
  );
}

/** A floating layer of the 3D scene. --z is its depth; each layer bobs on its own phase. */
const layer = "glass absolute rounded-2xl animate-float";

function Scene({ d }: { d: DashboardData }) {
  const rich = useRichMotion();
  const rx = useSpring(useMotionValue(8), { stiffness: 90, damping: 18 });
  const ry = useSpring(useMotionValue(-14), { stiffness: 90, damping: 18 });
  const top = d.mostValuable[0];
  const riser = d.risers[0];
  const trend = d.trend.map((t) => t.avgValue);
  return (
    <div
      className="relative hidden h-[320px] [perspective:1100px] sm:block"
      onPointerMove={(e) => {
        if (!rich) return;
        const r = e.currentTarget.getBoundingClientRect();
        ry.set(-14 + ((e.clientX - r.left) / r.width - 0.5) * 22);
        rx.set(8 - ((e.clientY - r.top) / r.height - 0.5) * 16);
      }}
      onPointerLeave={() => {
        ry.set(-14);
        rx.set(8);
      }}
    >
      <motion.div className="absolute inset-0" style={{ rotateX: rx, rotateY: ry, transformStyle: "preserve-3d" }}>
        <div aria-hidden className="absolute left-[18%] top-[8%] h-40 w-40 animate-float rounded-full bg-gradient-to-br from-accent-400/40 to-info/30 blur-2xl [--z:-60px]" />
        {trend.length > 1 && (
          <div className={`${layer} left-0 top-0 w-[56%] p-4 [--z:0px]`}>
            <p className="text-[11px] font-medium uppercase tracking-wide text-mist-400">Average recorded value</p>
            <p className="tabular mt-1 text-xl font-semibold text-mist-100">{formatEur(d.kpis.avgValue)}</p>
            <Sparkline values={trend} />
          </div>
        )}
        {top && (
          <Link to={`/players/${top.id}`} className={`${layer} right-0 top-[8.75rem] flex w-[60%] items-center gap-3 p-3.5 transition-shadow hover:shadow-glow [--z:70px] [animation-delay:-2.5s]`}>
            <PlayerAvatar name={top.name} src={top.imageUrl} />
            <span className="min-w-0 flex-1">
              <span className="block text-[11px] font-medium uppercase tracking-wide text-accent-400">Most valuable</span>
              <span className="block truncate text-sm font-semibold text-mist-100">{top.name}</span>
              <span className="block truncate text-xs text-mist-400">{top.club}</span>
            </span>
            <span className="tabular text-sm font-semibold text-mist-100">{formatEur(top.currentValue)}</span>
          </Link>
        )}
        {riser && (
          <Link to={`/players/${riser.id}`} className={`${layer} bottom-2 left-[8%] flex items-center gap-3 p-3 transition-shadow hover:shadow-glow [--z:130px] [animation-delay:-4.5s]`}>
            <PlayerAvatar name={riser.name} src={riser.imageUrl} size="sm" />
            <span className="min-w-0">
              <span className="block text-[11px] font-medium uppercase tracking-wide text-mist-400">Biggest riser, 12 months</span>
              <span className="flex items-center gap-2 text-sm font-medium text-mist-100">
                <span className="truncate">{riser.name}</span>
                <ChangeBadge ratio={riser.valueChange12m} />
              </span>
            </span>
          </Link>
        )}
      </motion.div>
    </div>
  );
}

export function Hero({ d }: { d?: DashboardData }) {
  return (
    <section aria-labelledby="hero-title" className="glass gradient-border relative overflow-hidden rounded-3xl p-6 sm:p-9">
      <div aria-hidden className="pointer-events-none absolute -right-24 -top-24 h-72 w-72 rounded-full bg-accent-500/15 blur-3xl" />
      <div className="relative grid items-center gap-8 lg:grid-cols-[1.05fr_1fr]">
        <div>
          <div className="mb-4 flex flex-wrap items-center gap-2 text-xs text-mist-400">
            {d ? (
              <>
                <DataLabelBadge label={d.dataLabel} />
                <span>Updated {formatDate(d.updatedAt)}</span>
              </>
            ) : (
              <Skeleton className="h-5 w-48" />
            )}
          </div>
          <h1 id="hero-title" className="text-gradient text-3xl font-semibold leading-[1.1] tracking-tight sm:text-5xl"><SplitText text="Football valuation intelligence" delay={0.15} /></h1>
          <p className="mt-4 max-w-xl text-sm leading-relaxed text-mist-300 sm:text-base">
            {d ? (
              <>
                Recorded market values for <strong className="tabular font-semibold text-mist-100"><CountUp value={d.kpis.players} format={formatNum} /></strong> players across{" "}
                <strong className="tabular font-semibold text-mist-100"><CountUp value={d.kpis.leagues} format={formatNum} /></strong> leagues. Model estimates are always kept separate and clearly labelled.
              </>
            ) : (
              "Recorded market values, model estimates kept separate and clearly labelled."
            )}
          </p>
          <div className="mt-7 flex flex-wrap gap-3">
            <LinkButton to="/players" variant="primary" icon={<Users className="h-4 w-4" aria-hidden />}>Browse players</LinkButton>
            <LinkButton to="/discover" icon={<Radar className="h-4 w-4" aria-hidden />}>Valuation gaps</LinkButton>
            <LinkButton to="/assistant" variant="ghost" icon={<Bot className="h-4 w-4" aria-hidden />}>Ask the assistant</LinkButton>
          </div>
        </div>
        {d ? <Scene d={d} /> : <Skeleton className="hidden h-[320px] w-full rounded-2xl sm:block" />}
      </div>
    </section>
  );
}
