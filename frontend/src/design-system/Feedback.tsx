import type { ReactNode } from "react";
import { AlertTriangle, SearchX } from "lucide-react";
import { cn } from "@/lib/cn";
import { Button } from "./Button";

/** Loading placeholder with a smooth diagonal sheen shimmer. */
export function Skeleton({ className }: { className?: string }) {
  return (
    <div className={cn("relative overflow-hidden rounded-xl bg-ink-800/70", className)} aria-hidden>
      <div className="absolute inset-0 -translate-x-full animate-shimmer bg-gradient-to-r from-transparent via-white/[0.07] to-transparent" />
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
  icon,
}: {
  title: string;
  description?: string;
  action?: ReactNode;
  icon?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center gap-2.5 px-6 py-12 text-center">
      <div className="mb-1 flex h-12 w-12 items-center justify-center rounded-2xl border border-ink-600/70 bg-ink-800/70 text-mist-300 shadow-card">
        {icon ?? <SearchX className="h-5 w-5" aria-hidden />}
      </div>
      <p className="font-display text-sm font-semibold text-mist-100">{title}</p>
      {description && <p className="max-w-sm text-xs leading-relaxed text-mist-400">{description}</p>}
      {action && <div className="mt-2">{action}</div>}
    </div>
  );
}

export function ErrorState({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const message = error instanceof Error ? error.message : "Something went wrong.";
  return (
    <div role="alert" className="flex flex-col items-center justify-center gap-2.5 px-6 py-12 text-center">
      <div className="mb-1 flex h-12 w-12 items-center justify-center rounded-2xl border border-down/30 bg-down/10 text-down">
        <AlertTriangle className="h-5 w-5" aria-hidden />
      </div>
      <p className="font-display text-sm font-semibold text-mist-100">We couldn’t load this</p>
      <p className="max-w-sm text-xs leading-relaxed text-mist-400">{message}</p>
      {onRetry && (
        <Button size="sm" onClick={onRetry} className="mt-2">
          Try again
        </Button>
      )}
    </div>
  );
}
