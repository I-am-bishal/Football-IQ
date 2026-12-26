import { useRef } from "react";
import { Link } from "react-router-dom";
import { motion, useMotionValue, useReducedMotion, useSpring } from "framer-motion";
import { ArrowUpRight, Globe2, Sparkles, TrendingUp, Users } from "lucide-react";
import { formatEur, formatNum } from "@/lib/format";
import { EASE_PREMIUM } from "./MotionPrimitives";
import type { Player } from "@/types";

interface Props {
  players?: number;
  leagues?: number;
  avgValue?: number;
  topPlayer?: Player;
  dataLabel?: string;
}

/**
 * Lightweight CSS-3D floating tactical visualization for the Executive Dashboard hero.
 * Uses real live stats & the top-valued player—zero fake numbers, zero Three.js bloat.
 */
export function HeroScene3D({ players, leagues, avgValue, topPlayer, dataLabel }: Props) {
  const reduced = useReducedMotion();
  const container = useRef<HTMLDivElement>(null);
  const mx = useMotionValue(0);
  const my = useMotionValue(0);
  const rx = useSpring(my, { stiffness: 120, damping: 18 });
  const ry = useSpring(mx, { stiffness: 120, damping: 18 });

  const onMove = (e: React.PointerEvent<HTMLDivElement>) => {
    if (reduced || e.pointerType !== "mouse" || !container.current) return;
    const rect = container.current.getBoundingClientRect();
    const nx = (e.clientX - rect.left) / rect.width - 0.5;
    const ny = (e.clientY - rect.top) / rect.height - 0.5;
    mx.set(nx * 16);
    my.set(-ny * 12);
  };

  return (
    <div
      ref={container}
      onPointerMove={onMove}
      onPointerLeave={() => {
        mx.set(0);
        my.set(0);
      }}
      className="relative flex min-h-[250px] items-center justify-center sm:min-h-[280px] lg:min-h-[300px]"
      style={{ perspective: 1200 }}
    >
      {/* Glowing radial pitch floor halo */}
      <div
        aria-hidden
        className="absolute inset-0 rounded-full bg-gradient-to-tr from-accent-500/15 via-cyanx/10 to-stadium/10 blur-3xl"
      />

      {/* Tilted 3D tactical stage */}
      <motion.div
        style={reduced ? undefined : { rotateX: rx, rotateY: ry, transformStyle: "preserve-3d" }}
        className="relative h-[230px] w-full max-w-[380px] sm:h-[250px]"
      >
        {/* Layered perspective pitch plane */}
        <motion.div
          aria-hidden
          initial={reduced ? undefined : { opacity: 0, scale: 0.92 }}
          animate={reduced ? undefined : { opacity: 1, scale: 1 }}
          transition={{ duration: 0.7, ease: EASE_PREMIUM }}
          className="absolute inset-x-4 bottom-2 top-8 rounded-2xl border border-accent-400/25 bg-gradient-to-br from-accent-500/[0.09] via-ink-850/40 to-cyanx/[0.07] backdrop-blur-sm"
          style={{ transform: "rotateX(52deg) translateZ(-28px)" }}
        >
          {/* Tactical pitch markings */}
          <div className="absolute inset-3 rounded-xl border border-accent-400/20" />
          <div className="absolute inset-y-3 left-1/2 w-px -translate-x-1/2 bg-accent-400/20" />
          <div className="absolute left-1/2 top-1/2 h-20 w-20 -translate-x-1/2 -translate-y-1/2 rounded-full border border-accent-400/25" />
          <div className="absolute left-1/2 top-1/2 h-2 w-2 -translate-x-1/2 -translate-y-1/2 rounded-full bg-accent-400 shadow-[0_0_16px_rgba(198,255,61,0.9)]" />
        </motion.div>

        {/* Main floating glass card: #1 Ranked Player (real live data) */}
        <motion.div
          initial={reduced ? undefined : { opacity: 0, y: 20 }}
          animate={reduced ? undefined : { opacity: 1, y: 0 }}
          transition={{ duration: 0.65, delay: 0.12, ease: EASE_PREMIUM }}
          className="glass-strong specular-highlight animated-border absolute left-1/2 top-1/2 z-20 w-[250px] -translate-x-1/2 -translate-y-1/2 rounded-2xl p-4 sm:w-[270px]"
          style={{ transform: "translate(-50%, -50%) translateZ(40px)" }}
        >
          <div className="flex items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5 text-[10px] font-semibold uppercase tracking-widest text-accent-300">
              <Sparkles className="h-3 w-3" aria-hidden />
              Top Recorded Value
            </span>
            <span className="rounded-full border border-accent-500/30 bg-accent-500/10 px-2 py-0.5 font-mono text-[10px] font-medium text-accent-300">
              {dataLabel === "DEMO" ? "DEMO" : "LIVE DB"}
            </span>
          </div>
          {topPlayer ? (
            <Link to={`/players/${topPlayer.id}`} className="group mt-3 block">
              <div className="flex items-start justify-between gap-2">
                <div className="min-w-0">
                  <p className="truncate font-display text-base font-bold text-mist-100 transition-colors group-hover:text-accent-300">
                    {topPlayer.name}
                  </p>
                  <p className="mt-0.5 truncate text-xs text-mist-400">
                    {topPlayer.position} · {topPlayer.club}
                  </p>
                </div>
                <ArrowUpRight
                  className="h-4 w-4 shrink-0 text-mist-400 transition-transform group-hover:-translate-y-0.5 group-hover:translate-x-0.5 group-hover:text-accent-300"
                  aria-hidden
                />
              </div>
              <div className="mt-3 flex items-baseline justify-between border-t border-ink-700/60 pt-3">
                <span className="tabular font-display text-2xl font-extrabold text-gradient">
                  {formatEur(topPlayer.currentValue)}
                </span>
                <span className="font-mono text-[11px] text-mist-400">{topPlayer.league}</span>
              </div>
            </Link>
          ) : (
            <div className="mt-3 space-y-2">
              <div className="h-4 w-32 rounded bg-ink-800/80" />
              <div className="h-3 w-24 rounded bg-ink-800/60" />
              <div className="mt-3 h-7 w-28 rounded bg-ink-800/80" />
            </div>
          )}
        </motion.div>

        {/* Floating chip top-left: Player pool */}
        <motion.div
          initial={reduced ? undefined : { opacity: 0, x: -16 }}
          animate={reduced ? undefined : { opacity: 1, x: 0 }}
          transition={{ duration: 0.6, delay: 0.25, ease: EASE_PREMIUM }}
          className="glass specular-highlight animate-float absolute left-0 top-1 z-30 flex items-center gap-2.5 rounded-xl px-3 py-2"
          style={{ transform: "translateZ(65px)" }}
        >
          <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-accent-500/15 text-accent-300">
            <Users className="h-3.5 w-3.5" aria-hidden />
          </span>
          <div>
            <p className="text-[10px] font-medium uppercase tracking-wider text-mist-400">Indexed</p>
            <p className="tabular font-mono text-xs font-semibold text-mist-100">{formatNum(players)}</p>
          </div>
        </motion.div>

        {/* Floating chip top-right: Leagues */}
        <motion.div
          initial={reduced ? undefined : { opacity: 0, x: 16 }}
          animate={reduced ? undefined : { opacity: 1, x: 0 }}
          transition={{ duration: 0.6, delay: 0.34, ease: EASE_PREMIUM }}
          className="glass specular-highlight animate-float-slow absolute right-0 top-4 z-30 flex items-center gap-2.5 rounded-xl px-3 py-2"
          style={{ transform: "translateZ(55px)" }}
        >
          <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-cyanx/15 text-cyanx">
            <Globe2 className="h-3.5 w-3.5" aria-hidden />
          </span>
          <div>
            <p className="text-[10px] font-medium uppercase tracking-wider text-mist-400">Leagues</p>
            <p className="tabular font-mono text-xs font-semibold text-mist-100">{formatNum(leagues)}</p>
          </div>
        </motion.div>

        {/* Floating chip bottom-right: Average market value */}
        <motion.div
          initial={reduced ? undefined : { opacity: 0, y: 16 }}
          animate={reduced ? undefined : { opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.42, ease: EASE_PREMIUM }}
          className="glass specular-highlight animate-float absolute bottom-0 right-2 z-30 flex items-center gap-2.5 rounded-xl px-3 py-2"
          style={{ transform: "translateZ(72px)", animationDelay: "1.4s" }}
        >
          <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-stadium/15 text-stadium">
            <TrendingUp className="h-3.5 w-3.5" aria-hidden />
          </span>
          <div>
            <p className="text-[10px] font-medium uppercase tracking-wider text-mist-400">Avg Value</p>
            <p className="tabular font-mono text-xs font-semibold text-mist-100">{formatEur(avgValue)}</p>
          </div>
        </motion.div>
      </motion.div>
    </div>
  );
}
