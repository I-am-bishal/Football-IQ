import type { ReactNode } from "react";
import { ExternalLink } from "lucide-react";
import { Badge } from "@/design-system";
import { formatDate } from "@/lib/format";
import type { SourceRef } from "@/types";

/** The one wording used wherever a figure is not in the loaded data. Never a zero, never a guess. */
export function Unavailable({ why }: { why?: string }) {
  return (
    <span className="text-sm font-normal italic text-mist-500" title={why}>
      Data unavailable
    </span>
  );
}

/** Where a block of figures came from and when. */
export function SourceNote({ sources, lastUpdated, extra }: { sources: SourceRef[]; lastUpdated?: string | null; extra?: ReactNode }) {
  if (!sources.length && !lastUpdated && !extra) return null;
  return (
    <p className="flex flex-wrap items-center gap-x-2 gap-y-1 text-[11px] leading-relaxed text-mist-500">
      {sources.length > 0 && <span>Source:</span>}
      {sources.map((s) => (
        <span key={s.name} className="inline-flex items-center gap-1.5">
          {s.url ? (
            <a href={s.url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-mist-400 underline decoration-ink-500 underline-offset-2 hover:text-accent-300">
              {s.name} <ExternalLink className="h-3 w-3" aria-hidden />
            </a>
          ) : (
            <span className="text-mist-400">{s.name}</span>
          )}
          <Badge>{s.label === "HISTORICAL_DATASET" ? "Historical dataset" : s.label === "VERIFIED_API" ? "Verified API" : s.label === "DEMO" ? "Demo" : s.label}</Badge>
          {s.retrievedAt && <span>loaded {formatDate(s.retrievedAt)}</span>}
        </span>
      ))}
      {lastUpdated && <span>· Last updated {formatDate(lastUpdated)}</span>}
      {extra && <span>· {extra}</span>}
    </p>
  );
}

export function Fact({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="min-w-0">
      <dt className="text-[11px] font-medium uppercase tracking-wide text-mist-500">{label}</dt>
      <dd className="mt-0.5 break-words text-sm font-medium text-mist-100">{children}</dd>
    </div>
  );
}
