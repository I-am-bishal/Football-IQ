import type { ReactNode } from "react";
import { motion, useReducedMotion } from "framer-motion";
import { Badge, ChangeBadge, DataLabelBadge } from "@/design-system";
import { PlayerPhoto } from "@/components/PlayerPhoto";
import { CountUp } from "@/components/fx/CountUp";
import { flagEmoji } from "@/lib/countries";
import { formatDate, formatEur } from "@/lib/format";
import { EASE } from "@/lib/motion";
import type { PlayerDetail } from "@/types";
import { Fact, Unavailable } from "./bits";

/** Header of the player profile: cinematic photo reveal, identity facts, current value, actions. */
export function ProfileHero({ p, actions }: { p: PlayerDetail; actions: ReactNode }) {
  const reduced = useReducedMotion();
  const flag = flagEmoji(p.nationality);
  const parts = p.name.trim().split(/\s+/);
  const last = parts.length > 1 ? parts.slice(1).join(" ") : parts[0];
  const first = parts.length > 1 ? parts[0] : "";
  const stat = (value: ReactNode, label: string) => (
    <div className="px-4 text-center first:pl-0 sm:px-7">
      <p className="tabular text-3xl font-semibold leading-none text-mist-100 sm:text-4xl">{value}</p>
      <p className="mt-2 text-[11px] font-medium uppercase tracking-[0.14em] text-mist-400">{label}</p>
    </div>
  );
  return (
    <section aria-labelledby="player-name" className="glass gradient-border relative overflow-hidden rounded-3xl">
      <div aria-hidden className="pointer-events-none absolute -left-20 -top-24 h-64 w-64 rounded-full bg-accent-500/15 blur-3xl" />
      <div className="relative flex flex-wrap items-center gap-x-8 gap-y-5 p-5 sm:p-7">
        <motion.div
          initial={reduced ? false : { opacity: 0, scale: 1.15, filter: "blur(12px)" }}
          animate={{ opacity: 1, scale: 1, filter: "blur(0px)" }}
          transition={{ duration: 0.9, ease: EASE }}
          className="shrink-0"
        >
          <PlayerPhoto name={p.name} src={p.imageUrl} eager round className="h-24 w-24 sm:h-32 sm:w-32" />
        </motion.div>

        <div className="min-w-0 flex-1 basis-56">
          {first && <p className="text-lg font-light tracking-wide text-mist-300 sm:text-2xl">{first}</p>}
          <div className="flex flex-wrap items-center gap-2">
            <h1 id="player-name" className="text-gradient text-3xl font-semibold leading-tight tracking-tight sm:text-5xl">{last}</h1>
            <DataLabelBadge label={p.dataLabel} />
          </div>
          {p.nickname && <p className="mt-1 text-sm italic text-mist-300">“{p.nickname}”</p>}
          <div className="mt-3 flex flex-wrap items-center gap-2">
            <Badge tone="accent">{p.position}</Badge>
            <Badge>{p.club}</Badge>
            <Badge>{p.league}</Badge>
            {p.shirtNumber != null && <Badge>#{p.shirtNumber}</Badge>}
          </div>
        </div>

        <div className="flex items-stretch divide-x divide-ink-600/50 max-sm:w-full max-sm:justify-between">
          {stat(p.age, "Age")}
          {stat(p.heightCm ?? <Unavailable />, "Cm")}
          {stat(p.foot ? p.foot.slice(0, 1).toUpperCase() + p.foot.slice(1) : <Unavailable />, "Foot")}
          {stat(<span title={p.nationality}>{flag ?? p.nationality.slice(0, 3).toUpperCase()}</span>, flag ? p.nationality : "Nation")}
        </div>
      </div>

      <div className="relative grid gap-x-8 gap-y-4 border-t border-ink-600/30 bg-ink-950/20 p-5 sm:grid-cols-2 sm:p-7 lg:grid-cols-[1fr_auto]">
        <dl className="grid grid-cols-2 gap-x-6 gap-y-4 sm:grid-cols-4">
          <Fact label="Full name">{p.fullName ?? <Unavailable />}</Fact>
          <Fact label="Date of birth">{p.dateOfBirth ? formatDate(p.dateOfBirth) : <Unavailable />}</Fact>
          <Fact label="Contract until">{p.contractExpires ? formatDate(p.contractExpires) : <Unavailable />}</Fact>
          <Fact label="Recorded value">
            <span className="tabular"><CountUp value={p.currentValue} format={formatEur} /></span>
          </Fact>
        </dl>
        <div className="flex flex-wrap items-center gap-2 lg:justify-end">
          <span className="mr-2 flex items-center gap-2 text-xs text-mist-400"><ChangeBadge ratio={p.valueChange12m} /> 12 months · as of {formatDate(p.valuationDate)}</span>
          {actions}
        </div>
      </div>
    </section>
  );
}
