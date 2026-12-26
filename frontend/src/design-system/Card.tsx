import type { HTMLAttributes, ReactNode } from "react";
import { cn } from "@/lib/cn";

export function Card({
  className,
  variant = "glass",
  ...rest
}: HTMLAttributes<HTMLDivElement> & { variant?: "glass" | "solid" | "glow" }) {
  return (
    <div
      className={cn(
        "rounded-2xl transition-all duration-300",
        variant === "glass" && "glass specular-highlight",
        variant === "solid" && "border border-ink-700/70 bg-ink-850/90 shadow-card",
        variant === "glow" && "glass-strong specular-highlight animated-border",
        className,
      )}
      {...rest}
    />
  );
}

interface CardHeaderProps {
  title: string;
  subtitle?: string;
  action?: ReactNode;
  icon?: ReactNode;
}

export function CardHeader({ title, subtitle, action, icon }: CardHeaderProps) {
  return (
    <div className="flex items-start justify-between gap-4 border-b border-ink-700/50 px-5 py-4">
      <div className="flex min-w-0 items-start gap-2.5">
        {icon && (
          <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border border-accent-500/20 bg-accent-500/10 text-accent-300">
            {icon}
          </span>
        )}
        <div className="min-w-0">
          <h2 className="font-display text-[15px] font-semibold tracking-tight text-mist-100">{title}</h2>
          {subtitle && <p className="mt-0.5 text-xs leading-relaxed text-mist-400">{subtitle}</p>}
        </div>
      </div>
      {action}
    </div>
  );
}

export function CardBody({ className, ...rest }: HTMLAttributes<HTMLDivElement>) {
  return <div className={cn("p-5", className)} {...rest} />;
}
