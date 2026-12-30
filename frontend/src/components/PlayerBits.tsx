import { Link } from "react-router-dom";
import { cn } from "@/lib/cn";
import { PlayerPhoto } from "@/components/PlayerPhoto";
import { formatEur } from "@/lib/format";
import { ChangeBadge } from "@/design-system";
import type { Player } from "@/types";

/** Round avatar: the player's photo when one was imported and loads, otherwise initials. */
export function PlayerAvatar({ name, src, size = "md" }: { name: string; src?: string | null; size?: "sm" | "md" | "lg" }) {
  return (
    <PlayerPhoto
      name={name}
      src={src}
      round
      zoom={false}
      className={cn("shrink-0", size === "sm" && "h-8 w-8", size === "md" && "h-10 w-10", size === "lg" && "h-16 w-16")}
    />
  );
}

/** Compact ranked list used on the dashboard (movers, most valuable, young talents). */
export function PlayerMiniList({ players, mode }: { players: Player[]; mode: "value" | "change" }) {
  return (
    <ul className="divide-y divide-ink-600/25">
      {players.map((p) => (
        <li key={p.id}>
          <Link
            to={`/players/${p.id}`}
            className="flex items-center gap-3 group rounded-xl px-5 py-2.5 transition-all duration-200 hover:translate-x-0.5 hover:bg-ink-700/40"
          >
            <PlayerAvatar name={p.name} src={p.imageUrl} size="sm" />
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
