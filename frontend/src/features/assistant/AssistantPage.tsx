import { useRef, useState } from "react";
import { Link } from "react-router-dom";
import { useMutation } from "@tanstack/react-query";
import { Send } from "lucide-react";
import { api } from "@/api/client";
import { PageHeader } from "@/components/PageHeader";
import { PlayerAvatar } from "@/components/PlayerBits";
import { Button, Card, CardBody, ErrorState, TextInput } from "@/design-system";
import { formatEur } from "@/lib/format";
import type { AssistantReply } from "@/types";

const EXAMPLES = ["Undervalued young strikers under 23", "Overvalued midfielders", "Most valuable defenders under €20m", "Top 5 goalkeepers"];

interface Turn { question: string; reply: AssistantReply }

export default function AssistantPage() {
  const [text, setText] = useState("");
  const [turns, setTurns] = useState<Turn[]>([]);
  const endRef = useRef<HTMLDivElement>(null);
  const ask = useMutation({
    mutationFn: (m: string) => api.assistant(m),
    onSuccess: (reply, question) => {
      setTurns((t) => [...t, { question, reply }]);
      setText("");
      setTimeout(() => endRef.current?.scrollIntoView({ behavior: "smooth" }), 50);
    },
  });
  const submit = (m: string) => { if (m.trim().length >= 2 && !ask.isPending) ask.mutate(m.trim()); };

  return (
    <>
      <PageHeader title="Scouting assistant" description="Ask in plain English. It is rule-based, with no language model: every answer is computed from this database and the stored model estimates, and it tells you when it does not understand." />
      <div className="space-y-4">
        {turns.length === 0 && (
          <Card>
            <CardBody>
              <p className="mb-3 text-sm text-mist-300">Try one of these:</p>
              <div className="flex flex-wrap gap-2">
                {EXAMPLES.map((e) => <button key={e} onClick={() => submit(e)} className="rounded-full border border-ink-600 px-3 py-1.5 text-xs text-mist-300 hover:border-accent-400 hover:text-mist-100">{e}</button>)}
              </div>
            </CardBody>
          </Card>
        )}
        {turns.map((t, i) => (
          <div key={i} className="space-y-2">
            <p className="ml-auto w-fit max-w-[85%] rounded-xl bg-ink-700 px-3.5 py-2 text-sm text-mist-100">{t.question}</p>
            <Card>
              <CardBody className="space-y-3">
                <p className="text-sm text-mist-100">{t.reply.answer}</p>
                {t.reply.players.length > 0 && (
                  <ul className="divide-y divide-ink-700/50 rounded-lg border border-ink-700/60">
                    {t.reply.players.map((p) => (
                      <li key={p.player.id}>
                        <Link to={`/players/${p.player.id}`} className="flex items-center gap-3 px-3 py-2 hover:bg-ink-800/60">
                          <PlayerAvatar name={p.player.name} src={p.player.imageUrl} size="sm" />
                          <span className="min-w-0 flex-1">
                            <span className="block truncate text-sm font-medium text-mist-100">{p.player.name}</span>
                            <span className="block truncate text-xs text-mist-400">{p.player.position} · {p.player.club} · {p.player.age}</span>
                          </span>
                          <span className="tabular text-right text-xs text-mist-300">
                            <span className="block text-sm text-mist-100">{formatEur(p.recordedEur)} recorded</span>
                            {p.estimateEur !== null && <span className="block">{formatEur(p.estimateEur)} model estimate</span>}
                          </span>
                        </Link>
                      </li>
                    ))}
                  </ul>
                )}
                {t.reply.compareIds && t.reply.compareIds.length > 1 && (
                  <Link className="text-sm text-accent-400 underline" to={`/compare?ids=${t.reply.compareIds.join(",")}`}>Open the comparison</Link>
                )}
                {t.reply.suggestions.length > 0 && (
                  <ul className="list-disc space-y-1 pl-4 text-xs text-mist-400">{t.reply.suggestions.map((s) => <li key={s}>{s}</li>)}</ul>
                )}
                {t.reply.caveats.map((c) => <p key={c} className="text-[11px] leading-relaxed text-mist-500">{c}</p>)}
              </CardBody>
            </Card>
          </div>
        ))}
        {ask.isError && <ErrorState error={ask.error} />}
        <div ref={endRef} />
        <form onSubmit={(e) => { e.preventDefault(); submit(text); }} className="sticky bottom-3 flex gap-2">
          <div className="flex-1"><TextInput aria-label="Your question" placeholder="e.g. undervalued midfielders under 24" maxLength={300} value={text} onChange={(e) => setText(e.target.value)} /></div>
          <Button type="submit" variant="primary" loading={ask.isPending} icon={<Send className="h-4 w-4" aria-hidden />}>Ask</Button>
        </form>
      </div>
    </>
  );
}
