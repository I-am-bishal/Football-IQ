import { Link } from "react-router-dom";
import { cn } from "@/lib/cn";
import { formatEur } from "@/lib/format";
import { ChangeBadge } from "@/design-system";
import type { Player } from "@/types";

/** Initials avatar. Photos are only shown when legitimately licensed; the demo set has none. */
export function PlayerAvatar({ name, size = "md" }: { name: string; size?: "sm" | "md" | "lg" }) {
  const initials = name
    .split(" ")
    .map((p) => p[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();
  return (
    <span
      aria-hidden
      className={cn(
        "flex shrink-0 items-center justify-center rounded-full border border-ink-600 bg-ink-800 font-semibold text-accent-300",
        size === "sm" && "h-8 w-8 text-[11px]",
        size === "md" && "h-10 w-10 text-xs",
        size === "lg" && "h-16 w-16 text-lg",
      )}
    >
      {initials}
    </span>
  );
}

/** Compact ranked list used on the dashboard (movers, most valuable, young talents). */
export function PlayerMiniList({ players, mode }: { players: Player[]; mode: "value" | "change" }) {
  return (
    <ul className="divide-y divide-ink-700/50">
      {players.map((p) => (
        <li key={p.id}>
          <Link
            to={`/players/${p.id}`}
            className="flex items-center gap-3 rounded-lg px-5 py-2.5 transition-colors hover:bg-ink-800/60"
          >
            <PlayerAvatar name={p.name} size="sm" />
            <span className="min-w-0 flex-1">
              <span className="block truncate text-sm font-medium text-mist-100">{p.name}</span>
              <span className="block truncate text-xs text-mist-400">
                {p.position} · {p.club} · {p.age}
              </span>
            </span>
            <span className="text-right">
              <span className="tabular block text-sm font-medium text-mist-100">{formatEur(p.currentValue)}</span>
              {mode === "change" && <ChangeBadge ratio={p.valueChange12m} />}
            </span>
          </Link>
        </li>
      ))}
    </ul>
  );
}
