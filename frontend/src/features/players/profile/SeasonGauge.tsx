import { motion } from "framer-motion";
import { SERIES_COLORS } from "@/components/charts/theme";
import { formatNum } from "@/lib/format";
import { EASE } from "@/lib/motion";

/** Half-circle gauge: goals (accent) and assists (red) for the latest loaded season, from real rows only. */
export function SeasonGauge({ season, goals, assists }: { season: string; goals: number; assists: number }) {
  const total = goals + assists;
  const R = 70, C = Math.PI * R; // half circumference
  const gShare = total ? goals / total : 0;
  const arc = `M 15 85 A ${R} ${R} 0 0 1 155 85`;
  return (
    <div className="glass flex flex-col items-center rounded-2xl p-4">
      <h3 className="self-start text-sm font-medium text-mist-100">Goals in {season}</h3>
      <svg viewBox="0 0 170 100" className="mt-2 w-full max-w-[240px]" role="img" aria-label={`${goals} goals and ${assists} assists in ${season}`}>
        <path d={arc} fill="none" stroke="rgb(var(--ink-700))" strokeWidth="12" strokeLinecap="round" />
        <motion.path d={arc} fill="none" stroke={SERIES_COLORS[0]} strokeWidth="12" strokeLinecap="round" strokeDasharray={C}
          initial={{ strokeDashoffset: C }} animate={{ strokeDashoffset: C * (1 - gShare) }} transition={{ duration: 1.1, ease: EASE }} />
        <motion.path d={arc} fill="none" stroke={SERIES_COLORS[1]} strokeWidth="12" strokeLinecap="round" strokeDasharray={`${C * (1 - gShare)} ${C}`} strokeDashoffset={-C * gShare}
          initial={{ opacity: 0 }} animate={{ opacity: total && assists ? 1 : 0 }} transition={{ duration: 0.6, delay: 0.9 }} />
        <text x="85" y="72" textAnchor="middle" className="fill-mist-100 text-[30px] font-semibold">{total ? formatNum(goals) : "—"}</text>
        <text x="85" y="90" textAnchor="middle" className="fill-mist-400 text-[9px] uppercase tracking-widest">goals</text>
      </svg>
      <div className="mt-1 flex gap-4 text-xs">
        <span className="inline-flex items-center gap-1.5 text-mist-300"><i className="h-2 w-2 rounded-full" style={{ background: SERIES_COLORS[0] }} />Goals <b className="tabular text-mist-100">{formatNum(goals)}</b></span>
        <span className="inline-flex items-center gap-1.5 text-mist-300"><i className="h-2 w-2 rounded-full" style={{ background: SERIES_COLORS[1] }} />Assists <b className="tabular text-mist-100">{formatNum(assists)}</b></span>
      </div>
    </div>
  );
}
