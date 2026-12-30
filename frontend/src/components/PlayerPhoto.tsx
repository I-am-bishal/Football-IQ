import { useEffect, useState } from "react";
import { cn } from "@/lib/cn";

const initialsOf = (name: string) => name.split(/\s+/).map((p) => p[0]).slice(0, 2).join("").toUpperCase();

/**
 * Player portrait. Shows the imported photo when there is one and it loads; otherwise a neutral silhouette with initials
 * (no photo is ever invented or substituted). The image is lazy-loaded, cropped to the face area, and zooms gently on hover of
 * the nearest `.group` ancestor or of itself. The photo is hotlinked from the URL as imported, never copied.
 */
export function PlayerPhoto({ name, src, className, eager = false, round = false, zoom = true }: { name: string; src?: string | null; className?: string; eager?: boolean; round?: boolean; zoom?: boolean }) {
  const [state, setState] = useState<"loading" | "ok" | "failed">(src ? "loading" : "failed");
  useEffect(() => setState(src ? "loading" : "failed"), [src]);
  const shape = round ? "rounded-full" : "rounded-2xl";
  return (
    <div className={cn("group/photo relative isolate overflow-hidden bg-gradient-to-br from-ink-700 to-ink-800 ring-1 ring-ink-600/60 transition-shadow duration-300 hover:shadow-glow", shape, className)}>
      {state !== "ok" && (
        <div aria-hidden className={cn("absolute inset-0 flex items-center justify-center", state === "loading" && "animate-pulse")}>
          <svg viewBox="0 0 100 100" className="h-[78%] w-[78%] text-ink-500/70" fill="currentColor">
            <circle cx="50" cy="36" r="17" />
            <path d="M12 100c2-24 17-38 38-38s36 14 38 38z" />
          </svg>
          {state === "failed" && <span className="absolute font-semibold tracking-wide text-accent-300 [font-size:clamp(0.7rem,28%,2.2rem)]">{initialsOf(name)}</span>}
        </div>
      )}
      {src && state !== "failed" && (
        <img
          src={src}
          alt={name}
          loading={eager ? "eager" : "lazy"}
          decoding="async"
          referrerPolicy="no-referrer"
          onLoad={() => setState("ok")}
          onError={() => setState("failed")}
          className={cn("h-full w-full object-cover object-top transition-all duration-700 ease-out", state === "ok" ? "opacity-100" : "opacity-0", zoom && "group-hover:scale-110 group-hover/photo:scale-110")}
        />
      )}
      <span aria-hidden className="pointer-events-none absolute inset-0 bg-gradient-to-t from-ink-950/30 via-transparent to-transparent opacity-0 transition-opacity duration-300 group-hover/photo:opacity-100" />
    </div>
  );
}
