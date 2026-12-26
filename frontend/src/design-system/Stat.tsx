import type { ReactNode } from "react";
import { TiltCard } from "@/components/motion/MotionPrimitives";
import { Card } from "./Card";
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
    <TiltCard maxTilt={5}>
      <Card className="group h-full p-5 hover:border-accent-500/30 hover:shadow-glow">
        <div className="flex items-center justify-between gap-2">
          <span className="text-xs font-medium tracking-wide text-mist-400">{label}</span>
          {icon && (
            <span className="flex h-8 w-8 items-center justify-center rounded-xl border border-accent-500/20 bg-accent-500/10 text-accent-300 transition-transform duration-300 group-hover:scale-110">
              {icon}
            </span>
          )}
        </div>
        {loading ? (
          <Skeleton className="mt-4 h-8 w-28" />
        ) : (
          <div className="tabular mt-3 font-display text-2xl font-bold tracking-tight text-mist-100 sm:text-[26px]">
            {value}
          </div>
        )}
        {hint && <p className="mt-1.5 text-[11px] leading-relaxed text-mist-500">{hint}</p>}
      </Card>
    </TiltCard>
  );
}
