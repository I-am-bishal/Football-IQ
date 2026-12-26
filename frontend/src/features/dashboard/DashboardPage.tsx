import { useQuery } from "@tanstack/react-query";
import { motion, useReducedMotion } from "framer-motion";
import {
  ArrowRight,
  Banknote,
  BarChart3,
  Globe2,
  MessageSquare,
  Sparkles,
  TrendingDown,
  TrendingUp,
  Trophy,
  Users,
} from "lucide-react";
import { api } from "@/api/client";
import { FilterBar } from "@/components/FilterBar";
import { HeroScene3D } from "@/components/motion/HeroScene3D";
import {
  AnimatedCounter,
  EASE_PREMIUM,
  Magnetic,
  Reveal,
  StaggerGrid,
  StaggerItem,
} from "@/components/motion/MotionPrimitives";
import { PlayerMiniList } from "@/components/PlayerBits";
import { AgeValueScatter, CountBarChart, HorizontalBarChart, ValueAreaChart } from "@/components/charts/Charts";
import {
  Card,
  CardBody,
  CardHeader,
  DataLabelBadge,
  EmptyState,
  ErrorState,
  LinkButton,
  Skeleton,
  Stat,
} from "@/design-system";
import { useUrlFilters } from "@/hooks/useUrlFilters";
import { formatDate, formatEur, formatNum } from "@/lib/format";
import type { Player } from "@/types";

function ListCard({
  title,
  subtitle,
  icon,
  players,
  mode,
  loading,
  emptyText,
}: {
  title: string;
  subtitle: string;
  icon?: React.ReactNode;
  players?: Player[];
  mode: "value" | "change";
  loading: boolean;
  emptyText: string;
}) {
  return (
    <Card className="overflow-hidden hover:border-accent-500/25">
      <CardHeader title={title} subtitle={subtitle} icon={icon} />
      {loading ? (
        <div className="space-y-3 p-5">
          {Array.from({ length: 5 }).map((_, i) => (
            <Skeleton key={i} className="h-11 w-full" />
          ))}
        </div>
      ) : players && players.length ? (
        <PlayerMiniList players={players} mode={mode} />
      ) : (
        <EmptyState title="Nothing to show" description={emptyText} />
      )}
    </Card>
  );
}

function ChartCard({
  title,
  subtitle,
  loading,
  children,
}: {
  title: string;
  subtitle?: string;
  loading: boolean;
  children: React.ReactNode;
}) {
  return (
    <Card className="h-full hover:border-accent-500/25">
      <CardHeader title={title} subtitle={subtitle} />
      <CardBody>{loading ? <Skeleton className="h-60 w-full" /> : children}</CardBody>
    </Card>
  );
}

export default function DashboardPage() {
  const reduced = useReducedMotion();
  const { filters, update, reset, activeCount } = useUrlFilters();
  const options = useQuery({ queryKey: ["filter-options"], queryFn: () => api.filterOptions() });
  const dash = useQuery({
    queryKey: ["dashboard", filters],
    queryFn: () => api.dashboard(filters),
    placeholderData: (prev) => prev,
  });

  const d = dash.data;
  const empty = d && d.kpis.players === 0;

  return (
    <div className="space-y-6">
      {/* Futuristic 3D Hero Section */}
      <section className="glass-strong specular-highlight relative overflow-hidden rounded-3xl px-6 py-7 sm:px-8 sm:py-9 lg:px-10">
        <div
          aria-hidden
          className="pointer-events-none absolute -right-20 -top-24 h-72 w-72 rounded-full bg-accent-500/12 blur-[100px]"
        />
        <div
          aria-hidden
          className="pointer-events-none absolute -bottom-24 left-12 h-60 w-60 rounded-full bg-stadium/12 blur-[90px]"
        />

        <div className="relative grid items-center gap-8 lg:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)]">
          <motion.div
            initial={reduced ? { opacity: 0 } : { opacity: 0, y: 14 }}
            animate={reduced ? { opacity: 1 } : { opacity: 1, y: 0 }}
            transition={{ duration: 0.55, ease: EASE_PREMIUM }}
            className="space-y-5"
          >
            <div className="flex flex-wrap items-center gap-2.5">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-accent-500/30 bg-accent-500/10 px-3 py-1 font-mono text-[10px] font-semibold uppercase tracking-[0.18em] text-accent-300">
                <Sparkles className="h-3 w-3" aria-hidden />
                Football Valuation Intelligence
              </span>
              {d && <DataLabelBadge label={d.dataLabel} />}
            </div>

            <h1 className="font-display text-3xl font-extrabold leading-[1.08] tracking-tight text-mist-100 sm:text-4xl lg:text-[42px]">
              Decode market value with <span className="text-gradient">precision & clarity</span>
            </h1>

            <p className="max-w-xl text-sm leading-relaxed text-mist-400 sm:text-[15px]">
              Explore recorded player valuations, league trajectories, and model-assisted estimates across global football—with transparent provenance on every figure.
            </p>

            <div className="flex flex-wrap items-center gap-3 pt-1">
              <Magnetic>
                <LinkButton to="/players" variant="primary" icon={<Users className="h-4 w-4" aria-hidden />}>
                  Explore players
                  <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" aria-hidden />
                </LinkButton>
              </Magnetic>
              <Magnetic>
                <LinkButton to="/assistant" variant="secondary" icon={<MessageSquare className="h-4 w-4" aria-hidden />}>
                  Ask assistant
                </LinkButton>
              </Magnetic>
            </div>

            {d && (
              <p className="font-mono text-[11px] text-mist-500">
                Latest snapshot · {formatDate(d.updatedAt)} · Figures shown are recorded values, not model estimates.
              </p>
            )}
          </motion.div>

          <HeroScene3D
            players={d?.kpis.players}
            leagues={d?.kpis.leagues}
            avgValue={d?.kpis.avgValue}
            topPlayer={d?.mostValuable[0]}
            dataLabel={d?.dataLabel}
          />
        </div>
      </section>

      <FilterBar options={options.data} filters={filters} onChange={update} onReset={reset} activeCount={activeCount} />

      {dash.isError ? (
        <Card>
          <ErrorState error={dash.error} onRetry={() => dash.refetch()} />
        </Card>
      ) : empty ? (
        <Card>
          <EmptyState
            title="No players match these filters"
            description="Try widening the age or value range, or clear a filter."
            action={
              <button type="button" onClick={reset} className="text-sm font-medium text-accent-400 hover:text-accent-300">
                Reset filters
              </button>
            }
          />
        </Card>
      ) : (
        <div className="space-y-6">
          {/* Animated KPI Row */}
          <StaggerGrid className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            <StaggerItem>
              <Stat
                label="Players"
                value={<AnimatedCounter value={d?.kpis.players} format={(n) => Math.round(n).toLocaleString("en-GB")} />}
                loading={!d}
                icon={<Users className="h-4 w-4" aria-hidden />}
              />
            </StaggerItem>
            <StaggerItem>
              <Stat
                label="Leagues covered"
                value={<AnimatedCounter value={d?.kpis.leagues} format={(n) => formatNum(Math.round(n))} />}
                loading={!d}
                icon={<Globe2 className="h-4 w-4" aria-hidden />}
              />
            </StaggerItem>
            <StaggerItem>
              <Stat
                label="Average value"
                value={<AnimatedCounter value={d?.kpis.avgValue} format={(n) => formatEur(n)} />}
                loading={!d}
                icon={<Banknote className="h-4 w-4" aria-hidden />}
              />
            </StaggerItem>
            <StaggerItem>
              <Stat
                label="Median value"
                value={<AnimatedCounter value={d?.kpis.medianValue} format={(n) => formatEur(n)} />}
                hint="Less skewed by superstars than the mean"
                loading={!d}
                icon={<Trophy className="h-4 w-4" aria-hidden />}
              />
            </StaggerItem>
          </StaggerGrid>

          {/* Charts Grid */}
          <div className="grid gap-6 lg:grid-cols-2">
            <Reveal delay={0.04}>
              <ChartCard title="Market value distribution" subtitle="Players per recorded-value bracket" loading={!d}>
                {d && <CountBarChart data={d.distribution} />}
              </ChartCard>
            </Reveal>
            <Reveal delay={0.08}>
              <ChartCard title="Age vs market value" subtitle="Each dot is a player; value axis is logarithmic" loading={!d}>
                {d && <AgeValueScatter data={d.ageValue} />}
              </ChartCard>
            </Reveal>
            <Reveal delay={0.04}>
              <ChartCard title="League-wise average value" subtitle="Mean recorded value per player" loading={!d}>
                {d && (
                  <HorizontalBarChart
                    valueLabel="Average value"
                    data={[...d.leagueValue]
                      .sort((a, b) => b.avgValue - a.avgValue)
                      .map((l) => ({
                        label: l.league,
                        value: l.avgValue,
                        sub: `${l.players} players · total ${formatEur(l.totalValue)}`,
                      }))}
                  />
                )}
              </ChartCard>
            </Reveal>
            <Reveal delay={0.08}>
              <ChartCard title="Position-wise average value" subtitle="Mean recorded value per player" loading={!d}>
                {d && (
                  <HorizontalBarChart
                    valueLabel="Average value"
                    data={[...d.positionValue]
                      .sort((a, b) => b.avgValue - a.avgValue)
                      .map((p) => ({ label: p.position, value: p.avgValue, sub: `${p.players} players` }))}
                  />
                )}
              </ChartCard>
            </Reveal>
          </div>

          <Reveal>
            <ChartCard
              title="Historical market value trend"
              subtitle="Mean recorded value of players who have a valuation at each date. The player pool changes over time, so read it as a trend, not a like-for-like index."
              loading={!d}
            >
              {d && <ValueAreaChart name="Average value" data={d.trend.map((t) => ({ date: t.date, value: t.avgValue }))} height={260} />}
            </ChartCard>
          </Reveal>

          {/* Ranked Lists */}
          <StaggerGrid className="grid gap-6 lg:grid-cols-2 xl:grid-cols-3">
            <StaggerItem>
              <ListCard
                title="Most valuable players"
                subtitle="Highest recorded value"
                icon={<Trophy className="h-3.5 w-3.5" aria-hidden />}
                players={d?.mostValuable}
                mode="value"
                loading={!d}
                emptyText="No players in this selection."
              />
            </StaggerItem>
            <StaggerItem>
              <ListCard
                title="Biggest value increases"
                subtitle="Last 12 months, players valued at €1M+"
                icon={<TrendingUp className="h-3.5 w-3.5" aria-hidden />}
                players={d?.risers}
                mode="change"
                loading={!d}
                emptyText="No players with a comparable valuation 12 months ago."
              />
            </StaggerItem>
            <StaggerItem>
              <ListCard
                title="Biggest value decreases"
                subtitle="Last 12 months, players valued at €1M+"
                icon={<TrendingDown className="h-3.5 w-3.5" aria-hidden />}
                players={d?.fallers}
                mode="change"
                loading={!d}
                emptyText="No players with a comparable valuation 12 months ago."
              />
            </StaggerItem>
            <StaggerItem>
              <ListCard
                title="Young rising talents"
                subtitle="Aged 21 or under, ranked by 12-month value change"
                icon={<Sparkles className="h-3.5 w-3.5" aria-hidden />}
                players={d?.youngTalents}
                mode="change"
                loading={!d}
                emptyText="No players aged 21 or under match these filters."
              />
            </StaggerItem>
            <StaggerItem>
              <ListCard
                title="Recently updated valuations"
                subtitle="Most recent recorded valuation dates"
                icon={<BarChart3 className="h-3.5 w-3.5" aria-hidden />}
                players={d?.recentlyUpdated}
                mode="value"
                loading={!d}
                emptyText="No players in this selection."
              />
            </StaggerItem>
          </StaggerGrid>
        </div>
      )}
    </div>
  );
}
