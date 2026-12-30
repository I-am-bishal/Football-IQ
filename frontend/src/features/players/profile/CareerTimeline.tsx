import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { ArrowRight, Route } from "lucide-react";
import { api } from "@/api/client";
import { Badge, Card, CardBody, CardHeader, EmptyState, ErrorState, Skeleton } from "@/design-system";
import { formatDate, formatEur } from "@/lib/format";
import { SourceNote, Unavailable } from "./bits";

export function CareerTimeline({ playerId }: { playerId: number }) {
  const q = useQuery({ queryKey: ["career", playerId], queryFn: () => api.career(playerId) });
  const c = q.data;
  return (
    <Card>
      <CardHeader title="Career timeline" subtitle="Transfers and previous clubs" />
      {q.isLoading ? (
        <CardBody className="space-y-3"><Skeleton className="h-6 w-2/3" /><Skeleton className="h-6 w-1/2" /><Skeleton className="h-6 w-3/4" /></CardBody>
      ) : q.isError ? (
        <ErrorState error={q.error} onRetry={() => void q.refetch()} />
      ) : !c || !c.available ? (
        <EmptyState icon={<Route className="h-5 w-5" aria-hidden />} title="Data unavailable" description={c?.note ?? "No transfer history is loaded for this player."} />
      ) : (
        <CardBody className="space-y-5">
          {c.summary && (
            <dl className="grid grid-cols-3 gap-3 text-sm">
              <div><dt className="text-[11px] uppercase tracking-wide text-mist-500">Moves</dt><dd className="tabular font-semibold text-mist-100">{c.summary.moves}</dd></div>
              <div><dt className="text-[11px] uppercase tracking-wide text-mist-500">Highest fee</dt><dd className="tabular font-semibold text-mist-100">{c.summary.highestFeeEur != null ? formatEur(c.summary.highestFeeEur) : <Unavailable />}</dd></div>
              <div><dt className="text-[11px] uppercase tracking-wide text-mist-500">Total fees</dt><dd className="tabular font-semibold text-mist-100" title="Shown only when every move has a stated fee">{c.summary.totalFeesEur != null ? formatEur(c.summary.totalFeesEur) : <Unavailable why={`Only ${c.summary.feesKnown} of ${c.summary.moves} moves state a fee`} />}</dd></div>
            </dl>
          )}
          {c.previousClubs.length > 0 && (
            <div>
              <p className="mb-2 text-[11px] font-medium uppercase tracking-wide text-mist-500">Previous clubs</p>
              <ul className="flex flex-wrap gap-1.5">
                {c.previousClubs.map((n) => <li key={n}><Badge>{n}</Badge></li>)}
                <li><Badge tone="accent">{c.currentClub} (current)</Badge></li>
              </ul>
            </div>
          )}
          <ol className="relative ml-2 space-y-4 border-l border-ink-600/50 pl-6">
            {c.transfers.map((t, i) => (
              <motion.li
                key={`${t.date}-${i}`}
                className="relative"
                initial={{ opacity: 0, x: -12 }}
                whileInView={{ opacity: 1, x: 0 }}
                viewport={{ once: true, margin: "0px 0px -10% 0px" }}
                transition={{ duration: 0.4, delay: Math.min(i, 6) * 0.05 }}
              >
                <span aria-hidden className="absolute -left-[31px] top-1.5 h-3 w-3 rounded-full border-2 border-accent-400 bg-ink-950 shadow-[0_0_10px_rgb(var(--accent-500)/0.6)]" />
                <p className="text-xs text-mist-500">{formatDate(t.date)}</p>
                <p className="flex flex-wrap items-center gap-x-2 text-sm font-medium text-mist-100">
                  <span>{t.fromClub ?? "Unknown club"}</span>
                  <ArrowRight className="h-3.5 w-3.5 text-accent-400" aria-hidden />
                  <span>{t.toClub ?? "Unknown club"}</span>
                </p>
                <p className="text-xs text-mist-400">{t.feeEur != null ? `Fee ${formatEur(t.feeEur)}` : "Fee not stated (free, loan or undisclosed)"}</p>
              </motion.li>
            ))}
          </ol>
          <SourceNote sources={c.sources} extra="Club names are written as in the source." />
        </CardBody>
      )}
    </Card>
  );
}
