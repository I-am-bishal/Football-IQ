import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import { Badge, ChangeBadge } from "@/design-system";
import { PlayerPhoto } from "@/components/PlayerPhoto";
import { flagEmoji } from "@/lib/countries";
import { formatEur } from "@/lib/format";
import type { Player } from "@/types";

/** Photo card for the grid view. Missing fields are shown as an em dash, never as a made-up value. */
export function PlayerCard({ p, checked, disabled, onToggle, maxCompare }: { p: Player; checked: boolean; disabled: boolean; onToggle: () => void; maxCompare: number }) {
  const flag = flagEmoji(p.nationality);
  return (
    <motion.li whileHover={{ y: -4 }} transition={{ type: "spring", stiffness: 300, damping: 22 }} className="glass group relative overflow-hidden rounded-2xl">
      <label className="absolute left-3 top-3 z-10 flex items-center gap-1.5 rounded-lg bg-ink-950/70 px-2 py-1 text-[11px] text-mist-300 backdrop-blur">
        <input
          type="checkbox"
          checked={checked}
          disabled={disabled}
          onChange={onToggle}
          aria-label={`Select ${p.name} for comparison`}
          title={disabled ? `You can compare up to ${maxCompare} players` : undefined}
          className="h-3.5 w-3.5 rounded border-ink-500 bg-ink-900 accent-emerald-500"
        />
        Compare
      </label>
      <Link to={`/players/${p.id}`} className="block focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-400">
        <PlayerPhoto name={p.name} src={p.imageUrl} className="aspect-[4/5] w-full rounded-none" zoom />
        <div className="absolute right-3 top-3 rounded-lg bg-ink-950/70 px-2 py-1 text-xs font-semibold text-mist-100 backdrop-blur">
          {p.shirtNumber != null ? `#${p.shirtNumber}` : "#—"}
        </div>
        <div className="space-y-2 p-4">
          <p className="truncate text-sm font-semibold text-mist-100 group-hover:text-accent-300">{p.name}</p>
          <p className="truncate text-xs text-mist-400">
            {flag && <span aria-hidden className="mr-1">{flag}</span>}
            {p.nationality} · age {p.age}
          </p>
          <div className="flex flex-wrap gap-1.5">
            <Badge tone="accent">{p.position}</Badge>
            <Badge>{p.club}</Badge>
          </div>
          <div className="flex items-center justify-between border-t border-ink-600/30 pt-2">
            <span className="tabular text-base font-semibold text-mist-100">{formatEur(p.currentValue)}</span>
            <ChangeBadge ratio={p.valueChange12m} />
          </div>
        </div>
      </Link>
    </motion.li>
  );
}
