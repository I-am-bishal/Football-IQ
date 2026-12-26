import type { InputHTMLAttributes, ReactNode, SelectHTMLAttributes } from "react";
import { ChevronDown } from "lucide-react";
import { cn } from "@/lib/cn";

const control =
  "h-10 w-full rounded-xl border border-ink-600/80 bg-ink-900/75 px-3 text-sm text-mist-100 backdrop-blur-sm placeholder:text-mist-500 transition-all duration-200 hover:border-ink-500 focus:border-accent-400/70 focus:bg-ink-900 focus:shadow-[0_0_0_3px_rgba(198,255,61,0.14)] focus:outline-none disabled:opacity-50";

export function Field({ label, children, className }: { label: string; children: ReactNode; className?: string }) {
  return (
    <label className={cn("flex min-w-0 flex-col gap-1.5", className)}>
      <span className="text-[10px] font-semibold uppercase tracking-widest text-mist-400">{label}</span>
      {children}
    </label>
  );
}

export function TextInput({ icon, className, ...rest }: InputHTMLAttributes<HTMLInputElement> & { icon?: ReactNode }) {
  return (
    <div className="relative">
      {icon && (
        <span className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-mist-500 transition-colors">
          {icon}
        </span>
      )}
      <input className={cn(control, icon && "pl-9", className)} {...rest} />
    </div>
  );
}

export function Select({ className, children, ...rest }: SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <div className="relative">
      <select className={cn(control, "appearance-none pr-8", className)} {...rest}>
        {children}
      </select>
      <ChevronDown className="pointer-events-none absolute right-2.5 top-1/2 h-4 w-4 -translate-y-1/2 text-mist-500" aria-hidden />
    </div>
  );
}
