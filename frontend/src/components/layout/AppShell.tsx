import { useEffect, useState, type FormEvent } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import { Activity, ArrowLeftRight, FlaskConical, LayoutDashboard, Menu, MessageSquare, Radar, Search, Users, X } from "lucide-react";
import { IS_DEMO } from "@/api/client";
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
    <Link to="/" className="flex items-center gap-2.5" aria-label="Football IQ home">
      <span className="flex h-8 w-8 items-center justify-center rounded-lg border border-accent-500/30 bg-accent-500/10 text-accent-400">
        <Activity className="h-4.5 w-4.5" aria-hidden />
      </span>
      <span className="text-[15px] font-semibold tracking-tight text-mist-100">
        Football <span className="text-accent-400">IQ</span>
      </span>
    </Link>
  );
}

function NavItems({ onNavigate }: { onNavigate?: () => void }) {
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
              "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
              isActive ? "bg-accent-500/10 text-accent-300" : "text-mist-400 hover:bg-ink-800 hover:text-mist-100",
            )
          }
        >
          <Icon className="h-4 w-4" aria-hidden />
          {label}
        </NavLink>
      ))}
    </nav>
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
      <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-mist-500" aria-hidden />
      <input
        value={q}
        onChange={(e) => setQ(e.target.value)}
        placeholder="Search players or clubs…"
        aria-label="Search players or clubs"
        className="h-9 w-full rounded-lg border border-ink-700 bg-ink-900 pl-9 pr-3 text-sm text-mist-100 placeholder:text-mist-500 hover:border-ink-600"
      />
    </form>
  );
}

export function AppShell() {
  const [open, setOpen] = useState(false);
  const { pathname } = useLocation();

  // Close the mobile drawer on navigation and scroll to top.
  useEffect(() => {
    setOpen(false);
    window.scrollTo({ top: 0 });
  }, [pathname]);

  return (
    <div className="min-h-full lg:grid lg:grid-cols-[240px_1fr]">
      {/* Desktop sidebar */}
      <aside className="hidden border-r border-ink-800 bg-ink-900/60 lg:sticky lg:top-0 lg:flex lg:h-screen lg:flex-col lg:px-4 lg:py-5">
        <div className="px-2 pb-6">
          <Logo />
        </div>
        <NavItems />
        <p className="mt-auto px-2 text-[11px] leading-relaxed text-mist-500">
          Model estimates are never presented as verified valuations.
        </p>
      </aside>

      <div className="flex min-w-0 flex-col">
        {IS_DEMO && (
          <div role="status" className="flex items-start gap-2 border-b border-warn/20 bg-warn/[0.07] px-4 py-2 text-xs text-warn sm:items-center sm:px-6">
            <FlaskConical className="mt-0.5 h-3.5 w-3.5 shrink-0 sm:mt-0" aria-hidden />
            <span>
              <strong className="font-semibold">Demo data.</strong> All players, clubs and statistics here are synthetic and fictional. None describes a real person.
            </span>
          </div>
        )}

        <header className="sticky top-0 z-20 flex h-14 items-center gap-3 border-b border-ink-800 bg-ink-950/85 px-4 backdrop-blur sm:px-6">
          <button
            type="button"
            className="rounded-lg p-2 text-mist-300 hover:bg-ink-800 lg:hidden"
            onClick={() => setOpen(true)}
            aria-label="Open navigation"
          >
            <Menu className="h-5 w-5" aria-hidden />
          </button>
          <div className="lg:hidden">
            <Logo />
          </div>
          <div className="ml-auto flex w-full max-w-sm justify-end lg:ml-0 lg:max-w-md lg:justify-start">
            <QuickSearch />
          </div>
        </header>

        <main className="mx-auto w-full max-w-[1400px] flex-1 px-4 py-6 sm:px-6">
          <Outlet />
        </main>
      </div>

      {/* Mobile drawer */}
      <AnimatePresence>
        {open && (
          <>
            <motion.div
              className="fixed inset-0 z-30 bg-black/60 lg:hidden"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setOpen(false)}
            />
            <motion.aside
              className="fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-ink-800 bg-ink-900 px-4 py-5 lg:hidden"
              initial={{ x: -260 }}
              animate={{ x: 0 }}
              exit={{ x: -260 }}
              transition={{ type: "tween", duration: 0.2 }}
              aria-label="Navigation"
            >
              <div className="flex items-center justify-between px-2 pb-6">
                <Logo />
                <button type="button" onClick={() => setOpen(false)} className="rounded-lg p-1.5 text-mist-400 hover:bg-ink-800" aria-label="Close navigation">
                  <X className="h-5 w-5" aria-hidden />
                </button>
              </div>
              <NavItems onNavigate={() => setOpen(false)} />
            </motion.aside>
          </>
        )}
      </AnimatePresence>
    </div>
  );
}
