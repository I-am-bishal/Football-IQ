import type { ReactNode } from "react";
import { motion, useReducedMotion } from "framer-motion";
import { Badge, ChangeBadge, DataLabelBadge } from "@/design-system";
import { PlayerPhoto } from "@/components/PlayerPhoto";
import { CountUp } from "@/components/fx/CountUp";
import { flagEmoji } from "@/lib/countries";
import { formatDate, formatEur } from "@/lib/format";
import type { PlayerDetail } from "@/types";
import { Fact, Unavailable } from "./bits";

/** Header of the player profile: cinematic photo reveal, identity facts, current value, actions. */
export function ProfileHero({ p, actions }: { p: PlayerDetail; actions: ReactNode }) {
  const reduced = useReducedMotion();
  const flag = flagEmoji(p.nationality);
  return (
    <section aria-labelledby="player-name" className="glass gradient-border relative overflow-hidden rounded-3xl">
      <div aria-hidden className="pointer-events-none absolute -left-20 -top-24 h-64 w-64 rounded-full bg-accent-500/15 blur-3xl" />
      <div className="relative grid gap-6 p-5 sm:p-7 md:grid-cols-[auto_1fr]">
        <motion.div
          initial={reduced ? false : { opacity: 0, scale: 1.14, filter: "blur(14px)", clipPath: "inset(12% 12% 12% 12% round 24px)" }}
          animate={{ opacity: 1, scale: 1, filter: "blur(0px)", clipPath: "inset(0% 0% 0% 0% round 24px)" }}
          transition={{ duration: 0.9, ease: [0.22, 1, 0.36, 1] }}
          className="mx-auto w-44 sm:w-52 md:mx-0 md:w-56"
        >
          <PlayerPhoto name={p.name} src={p.imageUrl} eager className="aspect-[4/5] w-full" />
        </motion.div>

        <div className="min-w-0">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2">
                <h1 id="player-name" className="text-gradient text-2xl font-semibold tracking-tight sm:text-4xl">{p.name}</h1>
                <DataLabelBadge label={p.dataLabel} />
              </div>
              {p.nickname && <p className="mt-1 text-sm italic text-mist-300">“{p.nickname}”</p>}
              <div className="mt-3 flex flex-wrap items-center gap-2">
                <Badge tone="accent">{p.position}</Badge>
                <Badge>{p.club}</Badge>
                <Badge>{p.league}</Badge>
              </div>
            </div>
            <div className="text-right">
              <p className="text-[11px] font-medium uppercase tracking-wide text-mist-500">Recorded market value</p>
              <p className="tabular text-3xl font-semibold tracking-tight text-mist-100 sm:text-4xl">
                <CountUp value={p.currentValue} format={formatEur} />
              </p>
              <p className="mt-1 flex items-center justify-end gap-2 text-xs text-mist-400">
                <ChangeBadge ratio={p.valueChange12m} /> <span>12 months · as of {formatDate(p.valuationDate)}</span>
              </p>
            </div>
          </div>

          <dl className="mt-6 grid grid-cols-2 gap-x-6 gap-y-4 border-t border-ink-600/30 pt-5 sm:grid-cols-3 lg:grid-cols-4">
            <Fact label="Full name">{p.fullName ?? <Unavailable />}</Fact>
            <Fact label="Nickname">{p.nickname ?? <Unavailable />}</Fact>
            <Fact label="Nationality">
              {flag && <span aria-hidden className="mr-1.5">{flag}</span>}
              {p.nationality}
            </Fact>
            <Fact label="Date of birth">
              {p.dateOfBirth ? `${formatDate(p.dateOfBirth)} · age ${p.age}` : <>Age {p.age}</>}
            </Fact>
            <Fact label="Height">{p.heightCm ? `${p.heightCm} cm` : <Unavailable />}</Fact>
            <Fact label="Preferred foot">{p.foot ?? <Unavailable />}</Fact>
            <Fact label="Shirt number">{p.shirtNumber != null ? `#${p.shirtNumber}` : <Unavailable />}</Fact>
            <Fact label="Contract until">{p.contractExpires ? formatDate(p.contractExpires) : <Unavailable />}</Fact>
          </dl>

          <div className="mt-5 flex flex-wrap gap-2">{actions}</div>
        </div>
      </div>
    </section>
  );
}
