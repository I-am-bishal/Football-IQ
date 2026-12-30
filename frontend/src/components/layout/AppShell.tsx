import { useEffect, useId, useState, type FormEvent } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import { Activity, ArrowLeftRight, Bookmark, Bot, LogIn, FlaskConical, LayoutDashboard, Menu, Radar, Search, Users, X } from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { api, IS_DEMO } from "@/api/client";
import { useUser } from "@/api/session";
import { AmbientBackground } from "@/components/fx/AmbientBackground";
import { IntroSplash } from "@/components/fx/IntroSplash";
import { ScrollProgress, useScrolled, useSpotlightPointer } from "@/components/fx/ScrollChrome";
import { useRichMotion } from "@/lib/useFinePointer";
import { HeaderMenu, ThemeToggle } from "./HeaderMenu";
import { cn } from "@/lib/cn";

const NAV = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/players", label: "Players", icon: Users, end: false },
  { to: "/compare", label: "Compare", icon: ArrowLeftRight, end: false },
  { to: "/discover", label: "Valuation gaps", icon: Radar, end: false },
  { to: "/lab", label: "What-if lab", icon: FlaskConical, end: false },
  { to: "/assistant", label: "Assistant", icon: Bot, end: false },
] as const;

function Logo({ compact = false }: { compact?: boolean }) {
  return (
    <Link to="/" className="flex items-center gap-2.5" aria-label="Football IQ home">
      <span className="flex h-9 w-9 items-center justify-center rounded-xl border border-accent-500/30 bg-gradient-to-br from-accent-500/25 to-info/15 text-accent-400 shadow-[0_0_20px_-4px_rgb(var(--accent-500)/0.5)]">
        <Activity className="h-4.5 w-4.5" aria-hidden />
      </span>
      <span className={cn("whitespace-nowrap text-[15px] font-semibold tracking-tight text-mist-100", compact && "hidden sm:inline")}>
        Football <span className="text-accent-400">IQ</span>
      </span>
    </Link>
  );
}

function NavItems({ onNavigate }: { onNavigate?: () => void }) {
  const user = useUser();
  const pill = useId(); // unique per instance: the desktop and mobile navs can both be mounted
  const items = IS_DEMO ? NAV : [...NAV, user ? { to: "/watchlists", label: "Watchlists", icon: Bookmark, end: false } : { to: "/login", label: "Sign in", icon: LogIn, end: false }];
  return (
    <nav aria-label="Primary" className="flex flex-col gap-1">
      {items.map(({ to, label, icon: Icon, end }) => (
        <NavLink
          key={to}
          to={to}
          end={end}
          onClick={onNavigate}
          className={({ isActive }) =>
            cn(
              "group relative flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-colors active:scale-[0.98]",
              isActive ? "text-accent-300" : "text-mist-400 hover:text-mist-100",
            )
          }
        >
          {({ isActive }) => (
            <>
              {isActive && (
                <motion.span layoutId={pill} className="absolute inset-0 rounded-xl border border-accent-500/25 bg-accent-500/10 shadow-[0_0_24px_-8px_rgb(var(--accent-500)/0.6)]" transition={{ type: "spring", stiffness: 420, damping: 34 }} />
              )}
              <Icon className="relative h-4 w-4 transition-transform duration-200 group-hover:scale-110" aria-hidden />
              <span className="relative">{label}</span>
            </>
          )}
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
    <form onSubmit={submit} role="search" className="relative w-full min-w-0 max-w-sm">
      <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-mist-500" aria-hidden />
      <input
        value={q}
        onChange={(e) => setQ(e.target.value)}
        placeholder="Search players or clubs…"
        aria-label="Search players or clubs"
        className="h-9 w-full rounded-xl border border-ink-600/70 bg-ink-900/50 pl-9 pr-3 text-sm text-mist-100 outline-none backdrop-blur transition-all placeholder:text-mist-500 hover:border-ink-500 focus:border-accent-500/70 focus:shadow-[0_0_0_3px_rgb(var(--accent-500)/0.18)] focus-visible:ring-0 focus-visible:ring-offset-0"
      />
    </form>
  );
}

function Footer({ sources }: { sources?: { name: string; label: string; url?: string | null }[] }) {
  return (
    <footer className="mt-8 border-t border-ink-600/30 px-4 py-6 text-xs text-mist-500 sm:px-6">
      <div className="mx-auto flex max-w-[1400px] flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <p className="max-w-2xl leading-relaxed">
          <span className="font-medium text-mist-400">Football IQ</span> · Recorded values come from the sources below. Model figures are <span className="text-mist-400">AI estimates</span>, never verified valuations, and are not financial advice.
        </p>
        <p className="shrink-0">
          {sources && sources.length > 0 ? `Data: ${sources.map((s) => `${s.name} (${s.label})`).join(", ")}` : "Data sources appear here once data is loaded."}
        </p>
      </div>
    </footer>
  );
}

export function AppShell() {
  const [open, setOpen] = useState(false);
  const { pathname } = useLocation();
  // The banner follows the data itself (not an env flag): it shows whenever any demo rows are present.
  const meta = useQuery({ queryKey: ["meta"], queryFn: () => api.meta(), staleTime: 5 * 60_000 });
  const scrolled = useScrolled();
  useSpotlightPointer(useRichMotion());
  const showDemoBanner = (meta.data?.labels.DEMO ?? 0) > 0;

  // Close the mobile drawer on navigation and scroll to top.
  useEffect(() => {
    setOpen(false);
    window.scrollTo({ top: 0 });
  }, [pathname]);

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[248px_1fr]">
      <AmbientBackground />
      <ScrollProgress />
      <IntroSplash />
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-[70] focus:rounded-xl focus:bg-accent-500 focus:px-4 focus:py-2 focus:text-sm focus:font-medium focus:text-onaccent">Skip to content</a>
      {/* Desktop sidebar */}
      <aside className="hidden border-r border-ink-600/30 bg-ink-900/40 backdrop-blur-xl lg:sticky lg:top-0 lg:flex lg:h-screen lg:flex-col lg:px-4 lg:py-5">
        <div className="px-2 pb-6">
          <Logo />
        </div>
        <NavItems />
        <div className="mt-auto space-y-2 px-2 text-[11px] leading-relaxed text-mist-500">
          {(meta.data?.sources?.length ?? 0) > 0 && (
            <div>
              <p className="font-medium text-mist-400">Data sources</p>
              <ul>
                {meta.data!.sources!.map((src) => (
                  <li key={src.name} title={src.license ?? undefined}>
                    {src.url ? <a className="underline" href={src.url} target="_blank" rel="noreferrer noopener">{src.name}</a> : src.name} <span className="text-mist-500">· {src.label}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
          <p>Model estimates are never presented as verified valuations.</p>
        </div>
      </aside>

      <div className="flex min-w-0 flex-col">
        {showDemoBanner && (
          <div role="status" className="flex items-start gap-2 border-b border-warn/20 bg-warn/[0.07] px-4 py-2 text-xs text-warn sm:items-center sm:px-6">
            <FlaskConical className="mt-0.5 h-3.5 w-3.5 shrink-0 sm:mt-0" aria-hidden />
            <span>
              <strong className="font-semibold">Demo data.</strong> All players, clubs and statistics here are synthetic and fictional. None describes a real person.
            </span>
          </div>
        )}

        <header className={cn("sticky top-0 z-20 flex items-center gap-3 border-b px-4 backdrop-blur-xl transition-all duration-300 sm:px-6", scrolled ? "h-12 border-ink-600/50 bg-ink-950/80 shadow-[0_8px_30px_-12px_rgb(0_0_0/0.6)]" : "h-14 border-ink-600/30 bg-ink-950/60")}>
          <button
            type="button"
            className="rounded-lg p-2 text-mist-300 hover:bg-ink-800 lg:hidden"
            onClick={() => setOpen(true)}
            aria-label="Open navigation"
          >
            <Menu className="h-5 w-5" aria-hidden />
          </button>
          <div className="lg:hidden">
            <Logo compact />
          </div>
          <div className="flex min-w-0 flex-1 justify-end lg:max-w-md lg:flex-none lg:justify-start">
            <QuickSearch />
          </div>
          <div className="flex shrink-0 items-center gap-2 lg:ml-auto">
            <ThemeToggle />
            <HeaderMenu />
          </div>
        </header>

        <main id="main" tabIndex={-1} className="mx-auto w-full max-w-[1400px] flex-1 px-4 py-6 outline-none sm:px-6">
          <motion.div key={pathname} initial={{ opacity: 0, y: 14 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.4, ease: [0.22, 1, 0.36, 1] }}>
            <Outlet />
          </motion.div>
        </main>
        <Footer sources={meta.data?.sources} />
      </div>

      {/* Mobile drawer */}
      <AnimatePresence>
        {open && (
          <>
            <motion.div
              className="fixed inset-0 z-30 bg-black/55 backdrop-blur-sm lg:hidden"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setOpen(false)}
            />
            <motion.aside
              className="fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-ink-600/40 bg-ink-900/95 px-4 py-5 backdrop-blur-xl lg:hidden"
              initial={{ x: -260 }}
              animate={{ x: 0 }}
              exit={{ x: -260 }}
              transition={{ type: "spring", stiffness: 380, damping: 38 }}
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
