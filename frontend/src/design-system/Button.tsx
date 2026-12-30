import { forwardRef, type ButtonHTMLAttributes, type ReactNode } from "react";
import { Link, type LinkProps } from "react-router-dom";
import { Loader2 } from "lucide-react";
import { cn } from "@/lib/cn";
import { Magnetic } from "@/components/fx/Magnetic";

type Variant = "primary" | "secondary" | "ghost";
type Size = "sm" | "md";

const base =
  "inline-flex select-none items-center justify-center gap-2 rounded-xl font-medium transition-all duration-200 active:translate-y-px active:scale-[0.97] disabled:cursor-not-allowed disabled:opacity-50 disabled:active:scale-100";
const variants: Record<Variant, string> = {
  primary: "bg-accent-500 text-onaccent hover:bg-accent-400 hover:shadow-glow",
  secondary: "border border-ink-600/80 bg-ink-800/70 text-mist-100 backdrop-blur hover:-translate-y-px hover:border-ink-500 hover:bg-ink-700/80",
  ghost: "text-mist-300 hover:bg-ink-800 hover:text-mist-100",
};
const sizes: Record<Size, string> = { sm: "h-8 px-3 text-xs", md: "h-10 px-4 text-sm" };

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  /** Magnetic pull toward the pointer. On by default for primary buttons. */
  magnetic?: boolean;
  variant?: Variant;
  size?: Size;
  loading?: boolean;
  icon?: ReactNode;
}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  { variant = "secondary", size = "md", loading, icon, className, children, disabled, magnetic, ...rest },
  ref,
) {
  const button = (
    <button
      ref={ref}
      className={cn(base, variants[variant], sizes[size], className)}
      disabled={disabled || loading}
      {...rest}
    >
      {loading ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> : icon}
      {children}
    </button>
  );
  return (magnetic ?? variant === "primary") && !disabled && !loading ? <Magnetic>{button}</Magnetic> : button;
});

interface LinkButtonProps extends LinkProps {
  magnetic?: boolean;
  variant?: Variant;
  size?: Size;
  icon?: ReactNode;
}

export function LinkButton({ variant = "secondary", size = "md", icon, className, children, magnetic, ...rest }: LinkButtonProps) {
  const link = (
    <Link className={cn(base, variants[variant], sizes[size], className)} {...rest}>
      {icon}
      {children}
    </Link>
  );
  return (magnetic ?? variant === "primary") ? <Magnetic>{link}</Magnetic> : link;
}
