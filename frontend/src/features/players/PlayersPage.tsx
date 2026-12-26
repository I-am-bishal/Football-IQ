import { useState } from "react";
import { Link } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { ArrowDown, ArrowRight, ArrowUp, ArrowUpDown, ChevronLeft, ChevronRight, X } from "lucide-react";
import { api } from "@/api/client";
import { FilterBar } from "@/components/FilterBar";
import { PageHeader } from "@/components/PageHeader";
import { EASE_PREMIUM, Magnetic } from "@/components/motion/MotionPrimitives";
import { PlayerAvatar } from "@/components/PlayerBits";
import { Button, Card, ChangeBadge, EmptyState, ErrorState, LinkButton, Skeleton } from "@/design-system";
import { useUrlFilters } from "@/hooks/useUrlFilters";
import { cn } from "@/lib/cn";
import { formatEur } from "@/lib/format";
import type { PlayerSortKey } from "@/types";

const PAGE_SIZE = 20;
const MAX_COMPARE = 4;
const SORT_KEYS: PlayerSortKey[] = ["name", "age", "currentValue", "valueChange12m"];

export default function PlayersPage() {
  const { filters, update, reset, activeCount, params, setParams } = useUrlFilters();
  const [selected, setSelected] = useState<number[]>([]);

  const rawSort = params.get("sort") as PlayerSortKey | null;
  const sort: PlayerSortKey = rawSort && SORT_KEYS.includes(rawSort) ? rawSort : "currentValue";
  const dir = params.get("dir") === "asc" ? "asc" : "desc";
  const page = Math.max(1, Number(params.get("page")) || 1);

  const options = useQuery({ queryKey: ["filter-options"], queryFn: () => api.filterOptions() });
  const result = useQuery({
    queryKey: ["players", filters, sort, dir, page],
    queryFn: () => api.searchPlayers({ ...filters, sort, dir, page, pageSize: PAGE_SIZE }),
    placeholderData: keepPreviousData,
  });

  const data = result.data;
  const totalPages = data ? Math.max(1, Math.ceil(data.total / data.pageSize)) : 1;

  const setSort = (key: PlayerSortKey) => {
    setParams(
      (prev) => {
        const next = new URLSearchParams(prev);
        const sameKey = sort === key;
        next.set("sort", key);
        next.set("dir", sameKey ? (dir === "asc" ? "desc" : "asc") : key === "name" ? "asc" : "desc");
        next.delete("page");
        return next;
      },
      { replace: true },
    );
  };

  const setPage = (p: number) =>
    setParams(
      (prev) => {
        const next = new URLSearchParams(prev);
        next.set("page", String(p));
        return next;
      },
      { replace: true },
    );

  const toggle = (id: number) =>
    setSelected((cur) => (cur.includes(id) ? cur.filter((x) => x !== id) : cur.length < MAX_COMPARE ? [...cur, id] : cur));

  const SortHeader = ({ k, children, align = "left" }: { k: PlayerSortKey; children: string; align?: "left" | "right" }) => {
    const active = sort === k;
    const Icon = !active ? ArrowUpDown : dir === "asc" ? ArrowUp : ArrowDown;
    return (
      <th
        scope="col"
        aria-sort={active ? (dir === "asc" ? "ascending" : "descending") : "none"}
        className={cn("px-4 py-3.5 font-medium", align === "right" && "text-right")}
      >
        <button
          type="button"
          onClick={() => setSort(k)}
          className={cn(
            "inline-flex items-center gap-1.5 rounded-md font-mono text-[10px] font-semibold uppercase tracking-widest transition-colors hover:text-mist-100",
            active ? "text-accent-300" : "text-mist-400",
          )}
        >
          {children}
          <Icon className="h-3 w-3" aria-hidden />
        </button>
      </th>
    );
  };

  return (
    <>
      <PageHeader
        eyebrow="Scouting Database"
        title="Players"
        description="Search the full player database. Values shown are recorded valuations."
        actions={
          selected.length >= 2 ? (
            <Magnetic>
              <LinkButton to={`/compare?ids=${selected.join(",")}`} variant="primary">
                Compare {selected.length} players
                <ArrowRight className="h-4 w-4" aria-hidden />
              </LinkButton>
            </Magnetic>
          ) : (
            <span className="rounded-full border border-ink-700/60 bg-ink-900/50 px-3 py-1 font-mono text-[11px] text-mist-400">
              Tick 2–{MAX_COMPARE} players to compare
            </span>
          )
        }
      />

      <FilterBar options={options.data} filters={filters} onChange={update} onReset={reset} activeCount={activeCount} showSearch />

      <Card className="mt-6 overflow-hidden">
        {result.isError ? (
          <ErrorState error={result.error} onRetry={() => result.refetch()} />
        ) : !data ? (
          <div className="space-y-2.5 p-5" aria-busy="true">
            {Array.from({ length: 8 }).map((_, i) => (
              <Skeleton key={i} className="h-12 w-full" />
            ))}
          </div>
        ) : data.items.length === 0 ? (
          <EmptyState
            title="No players found"
            description="Nothing matches this search. Check the spelling or loosen a filter."
            action={
              <Button size="sm" onClick={reset}>
                Reset filters
              </Button>
            }
          />
        ) : (
          <>
            <div className={cn("overflow-x-auto transition-opacity duration-200", result.isFetching && "opacity-60")}>
              <table className="w-full min-w-[760px] text-sm">
                <caption className="sr-only">Players matching the current filters</caption>
                <thead className="border-b border-ink-700/60 bg-ink-900/55">
                  <tr>
                    <th scope="col" className="w-10 px-4 py-3.5">
                      <span className="sr-only">Select for comparison</span>
                    </th>
                    <SortHeader k="name">Player</SortHeader>
                    <th scope="col" className="px-4 py-3.5 text-left font-mono text-[10px] font-semibold uppercase tracking-widest text-mist-400">
                      Club
                    </th>
                    <SortHeader k="age">Age</SortHeader>
                    <th scope="col" className="px-4 py-3.5 text-left font-mono text-[10px] font-semibold uppercase tracking-widest text-mist-400">
                      Nationality
                    </th>
                    <SortHeader k="currentValue" align="right">
                      Value
                    </SortHeader>
                    <SortHeader k="valueChange12m" align="right">
                      12m change
                    </SortHeader>
                  </tr>
                </thead>
                <tbody className="divide-y divide-ink-700/40">
                  {data.items.map((p) => {
                    const checked = selected.includes(p.id);
                    const full = !checked && selected.length >= MAX_COMPARE;
                    return (
                      <tr
                        key={p.id}
                        className={cn(
                          "group transition-colors duration-150 hover:bg-ink-800/55",
                          checked && "bg-accent-500/[0.06]",
                        )}
                      >
                        <td className="px-4 py-3">
                          <input
                            type="checkbox"
                            checked={checked}
                            disabled={full}
                            onChange={() => toggle(p.id)}
                            aria-label={`Select ${p.name} for comparison`}
                            title={full ? `You can compare up to ${MAX_COMPARE} players` : undefined}
                            className="h-4 w-4 cursor-pointer rounded border-ink-500 bg-ink-900 accent-emerald-500"
                          />
                        </td>
                        <td className="px-4 py-3">
                          <Link to={`/players/${p.id}`} className="flex items-center gap-3">
                            <PlayerAvatar name={p.name} size="sm" />
                            <span>
                              <span className="block font-medium text-mist-100 transition-colors group-hover:text-accent-300">
                                {p.name}
                              </span>
                              <span className="block text-xs text-mist-400">{p.position}</span>
                            </span>
                          </Link>
                        </td>
                        <td className="px-4 py-3 text-mist-300">
                          {p.club}
                          <span className="block text-xs text-mist-500">{p.league}</span>
                        </td>
                        <td className="tabular px-4 py-3 font-mono text-xs text-mist-300">{p.age}</td>
                        <td className="px-4 py-3 text-mist-300">{p.nationality}</td>
                        <td className="tabular px-4 py-3 text-right font-mono text-[13px] font-semibold text-mist-100">
                          {formatEur(p.currentValue)}
                        </td>
                        <td className="px-4 py-3 text-right">
                          <ChangeBadge ratio={p.valueChange12m} />
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            <div className="flex flex-col items-center justify-between gap-3 border-t border-ink-700/60 bg-ink-900/35 px-4 py-3.5 sm:flex-row">
              <p className="tabular font-mono text-xs text-mist-400" aria-live="polite">
                {(data.page - 1) * data.pageSize + 1}–{Math.min(data.page * data.pageSize, data.total)} of{" "}
                {data.total.toLocaleString("en-GB")} players
              </p>
              <div className="flex items-center gap-2">
                <Button size="sm" onClick={() => setPage(page - 1)} disabled={page <= 1} icon={<ChevronLeft className="h-4 w-4" aria-hidden />}>
                  Previous
                </Button>
                <span className="tabular px-2 font-mono text-xs text-mist-400">
                  {data.page} / {totalPages}
                </span>
                <Button size="sm" onClick={() => setPage(page + 1)} disabled={page >= totalPages}>
                  Next
                  <ChevronRight className="h-4 w-4" aria-hidden />
                </Button>
              </div>
            </div>
          </>
        )}
      </Card>

      {/* Floating glass compare tray */}
      <AnimatePresence>
        {selected.length > 0 && (
          <motion.div
            initial={{ opacity: 0, y: 24, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 24, scale: 0.96 }}
            transition={{ duration: 0.25, ease: EASE_PREMIUM }}
            className="fixed bottom-5 left-1/2 z-30 -translate-x-1/2"
          >
            <div className="glass-strong specular-highlight animated-border flex items-center gap-3 rounded-2xl px-4 py-2.5 shadow-glass">
              <span className="font-mono text-xs font-medium text-mist-100">
                <span className="text-accent-300">{selected.length}</span> / {MAX_COMPARE} selected
              </span>
              {selected.length >= 2 && (
                <LinkButton to={`/compare?ids=${selected.join(",")}`} variant="primary" size="sm">
                  Compare now
                  <ArrowRight className="h-3.5 w-3.5" aria-hidden />
                </LinkButton>
              )}
              <button
                type="button"
                onClick={() => setSelected([])}
                aria-label="Clear comparison selection"
                className="rounded-lg p-1.5 text-mist-400 transition-colors hover:bg-ink-800 hover:text-mist-100"
              >
                <X className="h-4 w-4" aria-hidden />
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}
