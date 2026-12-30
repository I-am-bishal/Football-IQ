import { useQuery } from "@tanstack/react-query";
import { api } from "@/api/client";
import { Card, CardBody, CardHeader } from "@/design-system";
import { formatNum } from "@/lib/format";

/** What is and is not loaded. Gaps are stated plainly so nothing blank looks like a zero. */
export function DataCoverage() {
  const q = useQuery({ queryKey: ["meta"], queryFn: () => api.meta(), staleTime: 5 * 60_000 });
  const c = q.data?.coverage;
  if (!c) return null;
  const row = (label: string, n: number, note?: string) => {
    const share = c.players ? n / c.players : 0;
    return (
      <li key={label}>
        <div className="mb-1 flex items-baseline justify-between gap-3 text-xs">
          <span className="font-medium text-mist-100">{label}</span>
          <span className="tabular text-mist-400">{n === 0 ? "None loaded" : `${formatNum(n)} of ${formatNum(c.players)} players`}</span>
        </div>
        <div className="h-1.5 overflow-hidden rounded-full bg-ink-700/60" role="presentation">
          <div className="h-full rounded-full bg-gradient-to-r from-accent-500 to-info" style={{ width: `${Math.max(n ? 2 : 0, share * 100)}%` }} />
        </div>
        {note && <p className="mt-1 text-[11px] text-mist-500">{note}</p>}
      </li>
    );
  };
  return (
    <Card>
      <CardHeader title="Data coverage" subtitle="What each profile section can show today" />
      <CardBody>
        <ul className="grid gap-4 sm:grid-cols-2">
          {row("Valuation history (2+ points)", c.withValuationHistory)}
          {row("Transfer history", c.withTransfers)}
          {row("Match statistics", c.withStatistics, c.withStatistics === 0 ? "Import an appearances file to fill goals, assists and appearances." : `${c.statisticSeasons} season(s) loaded`)}
          {row("Trophies and achievements", c.withAchievements, c.withAchievements === 0 ? "Needs a sourced achievements file." : undefined)}
        </ul>
        <p className="mt-4 text-[11px] text-mist-500">
          Player photos: {c.imagesEnabled ? "enabled by the server." : "switched off, so neutral placeholders are shown. Photos stay off until image licences are verified."}
        </p>
      </CardBody>
    </Card>
  );
}
