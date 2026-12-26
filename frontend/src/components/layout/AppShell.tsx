import { useEffect, useState, type FormEvent } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import {
  Activity,
  ArrowLeftRight,
  FlaskConical,
  LayoutDashboard,
  Menu,
  MessageSquare,
  Moon,
  Radar,
  Search,
  Sun,
  Users,
  X,
} from "lucide-react";
import { IS_DEMO } from "@/api/client";
import { AmbientCanvas } from "@/components/motion/AmbientCanvas";
import { EASE_PREMIUM } from "@/components/motion/MotionPrimitives";
import { useTheme } from "@/hooks/useTheme";
import { cn } from "@/lib/cn";

const NAV = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/players", label: "Players", icon: Users, end: false },
  { to: "/compare", label: "Compare", icon: ArrowLeftRight, end: false },
  { to: "/discovery", label: "Valuation gaps", icon: Radar, end: false },
  { to: "/lab", label: "What-if lab", icon: FlaskConical, end: false },
  { to: "/assistant", label: "Assistant", icon: MessageSquare, end: false },
] as const;

function Logo() {
  return (
    <Link to="/" className="group flex items-center gap-3" aria-label="Football IQ home">
      <span className="relative flex h-9 w-9 items-center justify-center rounded-xl border border-accent-400/35 bg-gradient-to-br from-accent-500/25 via-accent-500/10 to-cyanx/20 text-accent-300 shadow-[0_0_24px_-6px_rgba(16,185,129,0.55)] transition-transform duration-300 group-hover:scale-105">
        <Activity className="h-4 w-4" aria-hidden />
      </span>
      <span className="flex flex-col">
        <span className="font-display text-[15px] font-bold leading-none tracking-tight text-mist-100">
          Football <span className="text-gradient">IQ</span>
        </span>
        <span className="mt-1 font-mono text-[9px] font-medium uppercase tracking-[0.18em] text-mist-500">
          Intelligence
        </span>
      </span>
    </Link>
  );
}

function NavItems({ onNavigate, layoutPrefix }: { onNavigate?: () => void; layoutPrefix: string }) {
  return (
    <nav aria-label="Primary" className="flex flex-col gap-1">
      {NAV.map(({ to, label, icon: Icon, end }) => (
        <NavLink
          key={to}
          to={to}
          end={end}
          onClick={onNavigate}
          className={({ isActive }) =>
            cn(
              "group relative flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition-colors duration-200",
              isActive ? "text-accent-300" : "text-mist-400 hover:text-mist-100",
            )
          }
        >
          {({ isActive }) => (
            <>
              {isActive && (
                <motion.span
                  layoutId={`${layoutPrefix}-active-pill`}
                  transition={{ type: "spring", stiffness: 380, damping: 32 }}
                  className="absolute inset-0 rounded-xl border border-accent-500/25 bg-gradient-to-r from-accent-500/15 via-accent-500/10 to-cyanx/10 shadow-[0_0_20px_-8px_rgba(16,185,129,0.6)]"
                  aria-hidden
                />
              )}
              <span
                className={cn(
                  "relative z-10 flex h-7 w-7 items-center justify-center rounded-lg transition-colors duration-200",
                  isActive
                    ? "bg-accent-500/15 text-accent-300"
                    : "text-mist-400 group-hover:bg-ink-800/80 group-hover:text-mist-100",
                )}
              >
                <Icon className="h-4 w-4" aria-hidden />
              </span>
              <span className="relative z-10">{label}</span>
              {isActive && (
                <span
                  className="relative z-10 ml-auto h-1.5 w-1.5 rounded-full bg-accent-400 shadow-[0_0_8px_rgba(52,211,153,0.9)]"
                  aria-hidden
                />
              )}
            </>
          )}
        </NavLink>
      ))}
    </nav>
  );
}

function ThemeToggle() {
  const { theme, toggle } = useTheme();
  const isLight = theme === "light";
  return (
    <button
      type="button"
      onClick={toggle}
      aria-label={`Switch to ${isLight ? "dark" : "light"} mode`}
      title={`Switch to ${isLight ? "dark" : "light"} mode`}
      className="glass specular-highlight flex h-9 w-9 items-center justify-center rounded-xl text-mist-300 transition-all duration-200 hover:border-accent-500/35 hover:text-accent-300 active:scale-95"
    >
      <AnimatePresence mode="wait" initial={false}>
        <motion.span
          key={theme}
          initial={{ opacity: 0, rotate: -40, scale: 0.7 }}
          animate={{ opacity: 1, rotate: 0, scale: 1 }}
          exit={{ opacity: 0, rotate: 40, scale: 0.7 }}
          transition={{ duration: 0.18 }}
          className="flex"
        >
          {isLight ? <Moon className="h-4 w-4" aria-hidden /> : <Sun className="h-4 w-4" aria-hidden />}
        </motion.span>
      </AnimatePresence>
    </button>
  );
}

function QuickSearch() {
  const navigate = useNavigate();
  const [q, setQ] = useState("");
  const submit = (e: FormEvent) => {
    e.preventDefault();
    const term = q.trim();
    navigate(term ? `/players?q=${encodeURIComponent(term)}` : "/players");
    setQ("");
  };
  return (
    <form onSubmit={submit} role="search" className="relative w-full max-w-sm">
      <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-mist-500" aria-hidden />
      <input
        value={q}
        onChange={(e) => setQ(e.target.value)}
        placeholder="Search players or clubs…"
        aria-label="Search players or clubs"
        className="h-9 w-full rounded-xl border border-ink-600/70 bg-ink-900/65 pl-10 pr-3 text-sm text-mist-100 backdrop-blur-md placeholder:text-mist-500 transition-all duration-200 hover:border-ink-500 focus:border-accent-500/60 focus:bg-ink-900 focus:shadow-[0_0_0_3px_rgba(16,185,129,0.14)] focus:outline-none"
      />
    </form>
  );
}

export function AppShell() {
  const [open, setOpen] = useState(false);
  const { pathname } = useLocation();

  useEffect(() => {
    setOpen(false);
    window.scrollTo({ top: 0 });
  }, [pathname]);

  return (
    <div className="relative min-h-screen lg:grid lg:grid-cols-[260px_1fr]">
      <AmbientCanvas />

      {/* Desktop floating glass sidebar */}
      <aside className="hidden lg:sticky lg:top-0 lg:flex lg:h-screen lg:flex-col lg:p-4">
        <div className="glass-strong specular-highlight flex h-full flex-col rounded-2xl p-4">
          <div className="px-1.5 pb-6 pt-1">
            <Logo />
          </div>
          <p className="mb-2 px-3 font-mono text-[10px] font-semibold uppercase tracking-[0.18em] text-mist-500">
            Workspace
          </p>
          <NavItems layoutPrefix="desktop" />

          <div className="mt-auto space-y-3 pt-4">
            <div className="rounded-xl border border-ink-700/60 bg-ink-900/50 p-3">
              <div className="flex items-center gap-2 text-[11px] font-semibold text-mist-100">
                <span className="relative flex h-2 w-2" aria-hidden>
                  <span
                    className={cn(
                      "absolute inline-flex h-full w-full animate-ping rounded-full opacity-60",
                      IS_DEMO ? "bg-warn" : "bg-accent-400",
                    )}
                  />
                  <span
                    className={cn("relative inline-flex h-2 w-2 rounded-full", IS_DEMO ? "bg-warn" : "bg-accent-400")}
                  />
                </span>
                {IS_DEMO ? "Demo Dataset" : "Live Database"}
              </div>
              <p className="mt-1.5 text-[11px] leading-relaxed text-mist-500">
                Model estimates are always labelled <span className="font-mono text-mist-300">AI_ESTIMATE</span> and never replace recorded values.
              </p>
            </div>
          </div>
        </div>
      </aside>

      <div className="flex min-w-0 flex-col">
        {IS_DEMO && (
          <div
            role="status"
            className="flex items-start gap-2 border-b border-warn/25 bg-warn/[0.08] px-4 py-2 text-xs text-warn backdrop-blur-md sm:items-center sm:px-6"
          >
            <FlaskConical className="mt-0.5 h-3.5 w-3.5 shrink-0 sm:mt-0" aria-hidden />
            <span>
              <strong className="font-semibold">Demo data.</strong> All players, clubs and statistics here are synthetic and fictional. None describes a real person.
            </span>
          </div>
        )}

        {/* Sticky glass top header */}
        <header className="sticky top-0 z-20 px-4 pt-3 sm:px-6 lg:px-8 lg:pt-4">
          <div className="glass-strong specular-highlight mx-auto flex h-14 max-w-[1440px] items-center gap-3 rounded-2xl px-3.5 sm:px-4">
            <button
              type="button"
              className="rounded-xl p-2 text-mist-300 transition-colors hover:bg-ink-800/80 hover:text-mist-100 lg:hidden"
              onClick={() => setOpen(true)}
              aria-label="Open navigation"
            >
              <Menu className="h-5 w-5" aria-hidden />
            </button>
            <div className="lg:hidden">
              <Logo />
            </div>
            <div className="ml-auto flex flex-1 items-center justify-end gap-2.5 lg:ml-0 lg:justify-between">
              <div className="hidden w-full max-w-md sm:block">
                <QuickSearch />
              </div>
              <div className="flex items-center gap-2.5">
                <span className="hidden items-center gap-2 rounded-full border border-ink-700/70 bg-ink-900/50 px-3 py-1 font-mono text-[10px] font-medium text-mist-400 md:inline-flex">
                  <span
                    className={cn("h-1.5 w-1.5 rounded-full", IS_DEMO ? "bg-warn" : "bg-accent-400 shadow-[0_0_8px_rgba(52,211,153,0.9)]")}
                    aria-hidden
                  />
                  {IS_DEMO ? "SYNTHETIC MODE" : "REAL DATA · LIVE API"}
                </span>
                <ThemeToggle />
              </div>
            </div>
          </div>
        </header>

        <main className="mx-auto w-full max-w-[1440px] flex-1 px-4 py-6 sm:px-6 lg:px-8 lg:py-7">
          <Outlet />
        </main>

        {/* Clean footer */}
        <footer className="mx-auto mt-6 w-full max-w-[1440px] px-4 pb-8 pt-2 sm:px-6 lg:px-8">
          <div className="flex flex-col items-start justify-between gap-4 border-t border-ink-700/50 pt-5 text-xs text-mist-500 sm:flex-row sm:items-center">
            <div className="flex items-center gap-2.5">
              <span className="font-display font-semibold text-mist-300">Football IQ</span>
              <span aria-hidden>·</span>
              <span>Valuation analytics & scouting intelligence</span>
            </div>
            <nav aria-label="Footer" className="flex flex-wrap items-center gap-4">
              <Link to="/" className="transition-colors hover:text-accent-300">Dashboard</Link>
              <Link to="/players" className="transition-colors hover:text-accent-300">Players</Link>
              <Link to="/compare" className="transition-colors hover:text-accent-300">Compare</Link>
              <Link to="/discovery" className="transition-colors hover:text-accent-300">Valuation gaps</Link>
              <Link to="/assistant" className="transition-colors hover:text-accent-300">Assistant</Link>
            </nav>
          </div>
        </footer>
      </div>

      {/* Mobile glass drawer */}
      <AnimatePresence>
        {open && (
          <>
            <motion.div
              className="fixed inset-0 z-30 bg-black/60 backdrop-blur-sm lg:hidden"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.2 }}
              onClick={() => setOpen(false)}
            />
            <motion.aside
              className="glass-strong fixed inset-y-3 left-3 z-40 flex w-[272px] flex-col rounded-2xl p-4 lg:hidden"
              initial={{ x: -290, opacity: 0.8 }}
              animate={{ x: 0, opacity: 1 }}
              exit={{ x: -290, opacity: 0.8 }}
              transition={{ duration: 0.28, ease: EASE_PREMIUM }}
              aria-label="Navigation"
            >
              <div className="flex items-center justify-between px-1.5 pb-5">
                <Logo />
                <button
                  type="button"
                  onClick={() => setOpen(false)}
                  className="rounded-xl p-1.5 text-mist-400 transition-colors hover:bg-ink-800 hover:text-mist-100"
                  aria-label="Close navigation"
                >
                  <X className="h-5 w-5" aria-hidden />
                </button>
              </div>
              <div className="mb-4 sm:hidden">
                <QuickSearch />
              </div>
              <NavItems layoutPrefix="mobile" onNavigate={() => setOpen(false)} />
            </motion.aside>
          </>
        )}
      </AnimatePresence>
    </div>
  );
}
