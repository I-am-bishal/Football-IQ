import { useQuery } from "@tanstack/react-query";
import { Banknote, Globe2, Trophy, Users } from "lucide-react";
import { api } from "@/api/client";
import { FilterBar } from "@/components/FilterBar";
import { PageHeader } from "@/components/PageHeader";
import { PlayerMiniList } from "@/components/PlayerBits";
import { AgeValueScatter, CountBarChart, HorizontalBarChart, ValueAreaChart } from "@/components/charts/Charts";
import { Card, CardBody, CardHeader, DataLabelBadge, EmptyState, ErrorState, Skeleton, Stat } from "@/design-system";
import { useUrlFilters } from "@/hooks/useUrlFilters";
import { formatDate, formatEur, formatNum } from "@/lib/format";
import type { Player } from "@/types";

function ListCard({
  title,
  subtitle,
  players,
  mode,
  loading,
  emptyText,
}: {
  title: string;
  subtitle: string;
  players?: Player[];
  mode: "value" | "change";
  loading: boolean;
  emptyText: string;
}) {
  return (
    <Card className="overflow-hidden">
      <CardHeader title={title} subtitle={subtitle} />
      {loading ? (
        <div className="space-y-3 p-5">
          {Array.from({ length: 5 }).map((_, i) => (
            <Skeleton key={i} className="h-9 w-full" />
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
    <Card>
      <CardHeader title={title} subtitle={subtitle} />
      <CardBody>{loading ? <Skeleton className="h-60 w-full" /> : children}</CardBody>
    </Card>
  );
}

export default function DashboardPage() {
  const { filters, update, reset, activeCount } = useUrlFilters();
  const options = useQuery({ queryKey: ["filter-options"], queryFn: () => api.filterOptions() });
  const dash = useQuery({ queryKey: ["dashboard", filters], queryFn: () => api.dashboard(filters), placeholderData: (prev) => prev });

  const d = dash.data;
  const empty = d && d.kpis.players === 0;

  return (
    <>
      <PageHeader
        title="Executive dashboard"
        description="Market overview of recorded player valuations. Figures are recorded values, not model estimates."
        actions={
          d && (
            <div className="flex items-center gap-2 text-xs text-mist-400">
              <DataLabelBadge label={d.dataLabel} />
              <span>Updated {formatDate(d.updatedAt)}</span>
            </div>
          )
        }
      />

      <FilterBar options={options.data} filters={filters} onChange={update} onReset={reset} activeCount={activeCount} />

      {dash.isError ? (
        <Card className="mt-6">
          <ErrorState error={dash.error} onRetry={() => dash.refetch()} />
        </Card>
      ) : empty ? (
        <Card className="mt-6">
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
        <div className="mt-6 space-y-6">
          <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            <Stat label="Players" value={formatNum(d?.kpis.players)} loading={!d} icon={<Users className="h-4 w-4" aria-hidden />} />
            <Stat label="Leagues covered" value={formatNum(d?.kpis.leagues)} loading={!d} icon={<Globe2 className="h-4 w-4" aria-hidden />} />
            <Stat label="Average value" value={formatEur(d?.kpis.avgValue)} loading={!d} icon={<Banknote className="h-4 w-4" aria-hidden />} />
            <Stat
              label="Median value"
              value={formatEur(d?.kpis.medianValue)}
              hint="Less skewed by superstars than the mean"
              loading={!d}
              icon={<Trophy className="h-4 w-4" aria-hidden />}
            />
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <ChartCard title="Market value distribution" subtitle="Players per recorded-value bracket" loading={!d}>
              {d && <CountBarChart data={d.distribution} />}
            </ChartCard>
            <ChartCard title="Age vs market value" subtitle="Each dot is a player; value axis is logarithmic" loading={!d}>
              {d && <AgeValueScatter data={d.ageValue} />}
            </ChartCard>
            <ChartCard title="League-wise average value" subtitle="Mean recorded value per player" loading={!d}>
              {d && (
                <HorizontalBarChart
                  valueLabel="Average value"
                  data={[...d.leagueValue]
                    .sort((a, b) => b.avgValue - a.avgValue)
                    .map((l) => ({ label: l.league, value: l.avgValue, sub: `${l.players} players · total ${formatEur(l.totalValue)}` }))}
                />
              )}
            </ChartCard>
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
          </div>

          <ChartCard
            title="Historical market value trend"
            subtitle="Mean recorded value of players who have a valuation at each date. The player pool changes over time, so read it as a trend, not a like-for-like index."
            loading={!d}
          >
            {d && <ValueAreaChart name="Average value" data={d.trend.map((t) => ({ date: t.date, value: t.avgValue }))} height={240} />}
          </ChartCard>

          <div className="grid gap-6 lg:grid-cols-2 xl:grid-cols-3">
            <ListCard title="Most valuable players" subtitle="Highest recorded value" players={d?.mostValuable} mode="value" loading={!d} emptyText="No players in this selection." />
            <ListCard
              title="Biggest value increases"
              subtitle="Last 12 months, players valued at €1M+"
              players={d?.risers}
              mode="change"
              loading={!d}
              emptyText="No players with a comparable valuation 12 months ago."
            />
            <ListCard
              title="Biggest value decreases"
              subtitle="Last 12 months, players valued at €1M+"
              players={d?.fallers}
              mode="change"
              loading={!d}
              emptyText="No players with a comparable valuation 12 months ago."
            />
            <ListCard
              title="Young rising talents"
              subtitle="Aged 21 or under, ranked by 12-month value change"
              players={d?.youngTalents}
              mode="change"
              loading={!d}
              emptyText="No players aged 21 or under match these filters."
            />
            <ListCard
              title="Recently updated valuations"
              subtitle="Most recent recorded valuation dates"
              players={d?.recentlyUpdated}
              mode="value"
              loading={!d}
              emptyText="No players in this selection."
            />
          </div>
        </div>
      )}
    </>
  );
}
