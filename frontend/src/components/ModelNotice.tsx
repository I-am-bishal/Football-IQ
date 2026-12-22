import { FlaskConical } from "lucide-react";

/** Shown wherever a model output appears while the model was trained on synthetic data. */
export function DemoModelNotice({ show }: { show: boolean }) {
  if (!show) return null;
  return (
    <div role="note" className="flex gap-2 rounded-lg border border-warn/30 bg-warn/[0.07] p-2.5 text-xs text-warn">
      <FlaskConical className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden />
      <span>This model was trained on synthetic demo data. Treat results as a demonstration of the feature, not as real scouting information.</span>
    </div>
  );
}
