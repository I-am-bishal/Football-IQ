import { forwardRef, type ButtonHTMLAttributes, type ReactNode } from "react";
import { Link, type LinkProps } from "react-router-dom";
import { Loader2 } from "lucide-react";
import { cn } from "@/lib/cn";

type Variant = "primary" | "secondary" | "ghost";
type Size = "sm" | "md";

const base =
  "group relative inline-flex items-center justify-center gap-2 overflow-hidden rounded-xl font-medium transition-all duration-200 active:scale-[0.97] disabled:cursor-not-allowed disabled:opacity-50 disabled:active:scale-100";

const variants: Record<Variant, string> = {
  primary:
    "bg-gradient-to-r from-accent-400 via-accent-500 to-cyanx text-[#090D16] font-semibold shadow-[0_8px_28px_-10px_rgba(198,255,61,0.55)] hover:shadow-[0_12px_34px_-8px_rgba(198,255,61,0.75)] hover:brightness-105",
  secondary:
    "glass specular-highlight text-mist-100 hover:border-accent-400/40 hover:bg-ink-800/85 hover:shadow-[0_10px_28px_-14px_rgba(57,213,232,0.3)]",
  ghost: "text-mist-300 hover:bg-ink-800/75 hover:text-mist-100",
};

const sizes: Record<Size, string> = {
  sm: "h-8 px-3 text-xs",
  md: "h-10 px-4 text-sm",
};

function Sheen({ variant }: { variant: Variant }) {
  if (variant !== "primary") return null;
  return (
    <span
      aria-hidden
      className="pointer-events-none absolute inset-0 -translate-x-full bg-gradient-to-r from-transparent via-white/35 to-transparent transition-transform duration-700 group-hover:translate-x-full"
    />
  );
}

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: Size;
  loading?: boolean;
  icon?: ReactNode;
}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  { variant = "secondary", size = "md", loading, icon, className, children, disabled, ...rest },
  ref,
) {
  return (
    <button
      ref={ref}
      className={cn(base, variants[variant], sizes[size], className)}
      disabled={disabled || loading}
      {...rest}
    >
      <Sheen variant={variant} />
      {loading ? <Loader2 className="relative h-4 w-4 animate-spin" aria-hidden /> : icon && <span className="relative">{icon}</span>}
      <span className="relative">{children}</span>
    </button>
  );
});

interface LinkButtonProps extends LinkProps {
  variant?: Variant;
  size?: Size;
  icon?: ReactNode;
}

export function LinkButton({ variant = "secondary", size = "md", icon, className, children, ...rest }: LinkButtonProps) {
  return (
    <Link className={cn(base, variants[variant], sizes[size], className)} {...rest}>
      <Sheen variant={variant} />
      {icon && <span className="relative">{icon}</span>}
      <span className="relative inline-flex items-center gap-1.5">{children}</span>
    </Link>
  );
}
