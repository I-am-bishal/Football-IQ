import type { ReactNode } from "react";
import { TiltCard } from "@/components/fx/TiltCard";
import { Skeleton } from "./Feedback";

export function Stat({
  label,
  value,
  hint,
  loading,
  icon,
}: {
  label: string;
  value: ReactNode;
  hint?: string;
  loading?: boolean;
  icon?: ReactNode;
}) {
  return (
    <TiltCard className="p-4">
      <div className="flex items-center justify-between text-mist-400">
        <span className="text-xs font-medium">{label}</span>
        {icon && <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-accent-500/10 text-accent-400">{icon}</span>}
      </div>
      {loading ? (
        <Skeleton className="mt-3 h-7 w-24" />
      ) : (
        <p className="tabular mt-2 text-2xl font-semibold tracking-tight text-mist-100 sm:text-[1.7rem]">{value}</p>
      )}
      {hint && <p className="mt-1 text-xs text-mist-500">{hint}</p>}
    </TiltCard>
  );
}
