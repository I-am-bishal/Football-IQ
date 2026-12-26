import { Link } from "react-router-dom";
import { ChevronRight } from "lucide-react";
import { cn } from "@/lib/cn";
import { formatEur } from "@/lib/format";
import { ChangeBadge } from "@/design-system";
import type { Player } from "@/types";

const AVATAR_GRADIENTS = [
  "from-emerald-500/25 via-teal-500/15 to-cyan-500/25 text-accent-300 border-accent-500/30",
  "from-sky-500/25 via-blue-500/15 to-indigo-500/25 text-info border-info/30",
  "from-amber-500/20 via-orange-500/10 to-emerald-500/20 text-warn border-warn/30",
  "from-violet-500/25 via-purple-500/15 to-cyan-500/25 text-purple-300 border-purple-400/30",
] as const;

function colorFor(name: string) {
  let hash = 0;
  for (let i = 0; i < name.length; i++) hash = (hash * 31 + name.charCodeAt(i)) | 0;
  return AVATAR_GRADIENTS[Math.abs(hash) % AVATAR_GRADIENTS.length];
}

/** Initials avatar with subtle deterministic gradient halo. */
export function PlayerAvatar({ name, size = "md" }: { name: string; size?: "sm" | "md" | "lg" }) {
  const initials = name
    .split(" ")
    .filter(Boolean)
    .map((p) => p[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();
  return (
    <span
      aria-hidden
      className={cn(
        "flex shrink-0 items-center justify-center rounded-2xl border bg-gradient-to-br font-display font-bold tracking-tight shadow-inner",
        colorFor(name),
        size === "sm" && "h-9 w-9 rounded-xl text-[11px]",
        size === "md" && "h-11 w-11 rounded-xl text-xs",
        size === "lg" && "h-20 w-20 rounded-2xl text-2xl shadow-[0_12px_36px_-12px_rgba(16,185,129,0.4)]",
      )}
    >
      {initials}
    </span>
  );
}

/** Compact ranked list used on the dashboard (movers, most valuable, young talents). */
export function PlayerMiniList({ players, mode }: { players: Player[]; mode: "value" | "change" }) {
  return (
    <ul className="divide-y divide-ink-700/45">
      {players.map((p, idx) => (
        <li key={p.id}>
          <Link
            to={`/players/${p.id}`}
            className="group flex items-center gap-3 px-5 py-3 transition-all duration-200 hover:bg-ink-800/50"
          >
            <span className="w-4 shrink-0 font-mono text-[11px] font-medium text-mist-500 transition-colors group-hover:text-accent-300">
              {String(idx + 1).padStart(2, "0")}
            </span>
            <PlayerAvatar name={p.name} size="sm" />
            <span className="min-w-0 flex-1">
              <span className="block truncate text-sm font-medium text-mist-100 transition-colors group-hover:text-accent-300">
                {p.name}
              </span>
              <span className="block truncate text-xs text-mist-400">
                {p.position} · {p.club} · {p.age}
              </span>
            </span>
            <span className="text-right">
              <span className="tabular block font-mono text-[13px] font-semibold text-mist-100">
                {formatEur(p.currentValue)}
              </span>
              {mode === "change" && <ChangeBadge ratio={p.valueChange12m} />}
            </span>
            <ChevronRight
              className="h-3.5 w-3.5 shrink-0 -translate-x-1 text-mist-500 opacity-0 transition-all duration-200 group-hover:translate-x-0 group-hover:text-accent-300 group-hover:opacity-100"
              aria-hidden
            />
          </Link>
        </li>
      ))}
    </ul>
  );
}
