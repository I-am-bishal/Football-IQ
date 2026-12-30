import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import { Bookmark, LogIn, LogOut, Moon, Sun, UserRound } from "lucide-react";
import { IS_DEMO } from "@/api/client";
import { logout, useUser } from "@/api/session";
import { Menu, menuItem } from "@/components/Menu";
import { LinkButton } from "@/design-system";
import { cn } from "@/lib/cn";
import { setTheme, useTheme } from "@/lib/theme";

export function ThemeToggle() {
  const theme = useTheme();
  const next = theme === "dark" ? "light" : "dark";
  return (
    <button
      type="button"
      onClick={() => setTheme(next)}
      aria-label={`Switch to ${next} theme`}
      className="relative flex h-9 w-9 items-center justify-center rounded-xl border border-ink-600/70 bg-ink-800/60 text-mist-300 backdrop-blur transition-all hover:-translate-y-px hover:text-mist-100 active:scale-90"
    >
      <motion.span key={theme} initial={{ rotate: -90, opacity: 0, scale: 0.6 }} animate={{ rotate: 0, opacity: 1, scale: 1 }} transition={{ duration: 0.25 }}>
        {theme === "dark" ? <Moon className="h-4 w-4" aria-hidden /> : <Sun className="h-4 w-4" aria-hidden />}
      </motion.span>
    </button>
  );
}

/** Account / preferences dropdown. Demo mode has no accounts, so it only offers appearance. */
export function HeaderMenu() {
  const user = useUser();
  const theme = useTheme();
  const initials = user?.displayName.split(/\s+/).map((w) => w[0]).slice(0, 2).join("").toUpperCase();

  if (!IS_DEMO && !user) {
    return <LinkButton to="/login" size="sm" variant="primary" icon={<LogIn className="h-3.5 w-3.5" aria-hidden />} aria-label="Sign in"><span className="hidden sm:inline">Sign in</span></LinkButton>;
  }
  return (
    <Menu
      label={user ? "Account menu" : "Preferences"}
      trigger={({ open }) => (
        <span className={cn("flex h-9 items-center gap-2 rounded-xl border border-ink-600/70 bg-ink-800/60 px-2.5 text-sm text-mist-300 backdrop-blur transition-colors hover:text-mist-100", open && "border-accent-500/50 text-mist-100")}>
          {user ? <span className="flex h-5 w-5 items-center justify-center rounded-full bg-accent-500/20 text-[10px] font-semibold text-accent-300">{initials}</span> : <UserRound className="h-4 w-4" aria-hidden />}
          <span className="hidden max-w-[8rem] truncate sm:inline">{user ? user.displayName : "Preferences"}</span>
        </span>
      )}
    >
      {(close) => (
        <>
          {user ? (
            <div className="px-3 pb-2 pt-1.5">
              <p className="truncate text-sm font-medium text-mist-100">{user.displayName}</p>
              <p className="truncate text-xs text-mist-400">{user.email} · {user.role}</p>
            </div>
          ) : (
            <p className="px-3 pb-2 pt-1.5 text-xs text-mist-400">Browser-only demo: no accounts. Run the API for sign-in and watchlists.</p>
          )}
          <div role="group" aria-label="Appearance" className="mx-1.5 mb-1.5 grid grid-cols-2 gap-1 rounded-xl bg-ink-900/60 p-1">
            {(["dark", "light"] as const).map((t) => (
              <button key={t} type="button" role="menuitemradio" aria-checked={theme === t} onClick={() => setTheme(t)} className={cn("flex items-center justify-center gap-1.5 rounded-lg px-2 py-1.5 text-xs font-medium capitalize transition-colors focus-visible:ring-0 focus-visible:ring-offset-0", theme === t ? "bg-accent-500/15 text-accent-300" : "text-mist-400 hover:text-mist-100")}>
                {t === "dark" ? <Moon className="h-3.5 w-3.5" aria-hidden /> : <Sun className="h-3.5 w-3.5" aria-hidden />}
                {t}
              </button>
            ))}
          </div>
          {user && (
            <>
              <Link role="menuitem" to="/watchlists" onClick={close} className={menuItem}><Bookmark className="h-4 w-4" aria-hidden /> Watchlists</Link>
              <button type="button" role="menuitem" onClick={() => { close(); void logout(); }} className={menuItem}><LogOut className="h-4 w-4" aria-hidden /> Sign out</button>
            </>
          )}
        </>
      )}
    </Menu>
  );
}
