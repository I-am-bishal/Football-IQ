import { useRef, useState } from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import { useMutation } from "@tanstack/react-query";
import { Bot, Send, Sparkles } from "lucide-react";
import { api } from "@/api/client";
import { EASE_PREMIUM } from "@/components/motion/MotionPrimitives";
import { PageHeader } from "@/components/PageHeader";
import { PlayerAvatar } from "@/components/PlayerBits";
import { Button, Card, CardBody, ErrorState, TextInput } from "@/design-system";
import { formatEur } from "@/lib/format";
import type { AssistantReply } from "@/types";

const EXAMPLES = [
  "Top 5 forwards",
  "Most valuable defenders under €20m",
  "Undervalued young strikers under 23",
  "Top 5 goalkeepers",
];

interface Turn {
  question: string;
  reply: AssistantReply;
}

export default function AssistantPage() {
  const [text, setText] = useState("");
  const [turns, setTurns] = useState<Turn[]>([]);
  const endRef = useRef<HTMLDivElement>(null);
  const ask = useMutation({
    mutationFn: (m: string) => api.assistant(m),
    onSuccess: (reply, question) => {
      setTurns((t) => [...t, { question, reply }]);
      setText("");
      setTimeout(() => endRef.current?.scrollIntoView({ behavior: "smooth" }), 60);
    },
  });
  const submit = (m: string) => {
    if (m.trim().length >= 2 && !ask.isPending) ask.mutate(m.trim());
  };

  return (
    <>
      <PageHeader
        eyebrow="Rule-Based Intelligence"
        title="Scouting assistant"
        description="Ask in plain English. There is no language model involved: every answer is computed directly from this database and stored model estimates, and it tells you when it cannot answer."
      />
      <div className="space-y-4">
        {turns.length === 0 && (
          <Card variant="glow" className="overflow-hidden">
            <CardBody className="space-y-4 p-6 sm:p-8">
              <div className="flex items-center gap-3">
                <span className="flex h-11 w-11 items-center justify-center rounded-2xl border border-accent-400/35 bg-accent-500/10 text-accent-400 shadow-[0_0_24px_-8px_rgba(198,255,61,0.55)]">
                  <Bot className="h-5 w-5" aria-hidden />
                </span>
                <div>
                  <h2 className="font-display text-base font-bold text-mist-100">Ready to query the live database</h2>
                  <p className="text-xs text-mist-400">Pick a prompt below or type your own question.</p>
                </div>
              </div>
              <div className="flex flex-wrap gap-2">
                {EXAMPLES.map((e) => (
                  <button
                    key={e}
                    type="button"
                    onClick={() => submit(e)}
                    className="group inline-flex items-center gap-1.5 rounded-full border border-ink-600/80 bg-ink-900/60 px-3.5 py-2 text-xs font-medium text-mist-300 transition-all duration-200 hover:-translate-y-0.5 hover:border-accent-400/50 hover:bg-accent-500/10 hover:text-accent-300"
                  >
                    <Sparkles className="h-3 w-3 text-accent-400 opacity-70 group-hover:opacity-100" aria-hidden />
                    {e}
                  </button>
                ))}
              </div>
            </CardBody>
          </Card>
        )}

        {turns.map((t, i) => (
          <motion.div
            key={i}
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.35, ease: EASE_PREMIUM }}
            className="space-y-3"
          >
            <p className="ml-auto w-fit max-w-[85%] rounded-2xl rounded-tr-sm border border-accent-500/25 bg-gradient-to-r from-accent-500/15 to-cyanx/10 px-4 py-2.5 text-sm font-medium text-mist-100 shadow-card">
              {t.question}
            </p>
            <Card className="overflow-hidden">
              <CardBody className="space-y-3.5">
                <p className="text-sm leading-relaxed text-mist-100">{t.reply.answer}</p>
                {t.reply.players.length > 0 && (
                  <ul className="divide-y divide-ink-700/50 overflow-hidden rounded-xl border border-ink-700/60 bg-ink-900/40">
                    {t.reply.players.map((p) => (
                      <li key={p.player.id}>
                        <Link
                          to={`/players/${p.player.id}`}
                          className="group flex items-center gap-3 px-4 py-2.5 transition-colors hover:bg-ink-800/60"
                        >
                          <PlayerAvatar name={p.player.name} size="sm" />
                          <span className="min-w-0 flex-1">
                            <span className="block truncate text-sm font-medium text-mist-100 transition-colors group-hover:text-accent-300">
                              {p.player.name}
                            </span>
                            <span className="block truncate text-xs text-mist-400">
                              {p.player.position} · {p.player.club} · {p.player.age}
                            </span>
                          </span>
                          <span className="tabular text-right text-xs text-mist-300">
                            <span className="block font-mono text-sm font-semibold text-mist-100">
                              {formatEur(p.recordedEur)}
                            </span>
                            {p.estimateEur !== null && (
                              <span className="block text-[11px] text-accent-300">
                                {formatEur(p.estimateEur)} estimate
                              </span>
                            )}
                          </span>
                        </Link>
                      </li>
                    ))}
                  </ul>
                )}
                {t.reply.compareIds && t.reply.compareIds.length > 1 && (
                  <Link className="inline-block text-sm font-medium text-accent-300 underline underline-offset-4 hover:text-accent-400" to={`/compare?ids=${t.reply.compareIds.join(",")}`}>
                    Open comparison
                  </Link>
                )}
                {t.reply.suggestions.length > 0 && (
                  <ul className="list-disc space-y-1 pl-4 text-xs text-mist-400">
                    {t.reply.suggestions.map((s) => (
                      <li key={s}>{s}</li>
                    ))}
                  </ul>
                )}
                {t.reply.caveats.map((c) => (
                  <p key={c} className="text-[11px] leading-relaxed text-mist-500">
                    {c}
                  </p>
                ))}
              </CardBody>
            </Card>
          </motion.div>
        ))}

        {ask.isError && <ErrorState error={ask.error} />}
        <div ref={endRef} />

        <form
          onSubmit={(e) => {
            e.preventDefault();
            submit(text);
          }}
          className="glass-strong sticky bottom-4 flex gap-2 rounded-2xl p-2"
        >
          <div className="flex-1">
            <TextInput
              aria-label="Your question"
              placeholder="e.g. top 5 midfielders under €30m"
              maxLength={300}
              value={text}
              onChange={(e) => setText(e.target.value)}
            />
          </div>
          <Button type="submit" variant="primary" loading={ask.isPending} icon={<Send className="h-4 w-4" aria-hidden />}>
            Ask
          </Button>
        </form>
      </div>
    </>
  );
}
