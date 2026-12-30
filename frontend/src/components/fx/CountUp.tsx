import { useEffect, useLayoutEffect, useRef } from "react";
import { animate, useInView, useReducedMotion } from "framer-motion";

/** Counts from 0 to `value` once visible. Screen readers get the final text; reduced motion shows it immediately. */
export function CountUp({ value, format }: { value: number; format: (n: number) => string }) {
  const ref = useRef<HTMLSpanElement>(null);
  const inView = useInView(ref, { once: true });
  const reduced = useReducedMotion();
  // Start from zero before the count begins (not under reduced motion) so the final figure does not flash first.
  useLayoutEffect(() => {
    if (!reduced && ref.current) ref.current.textContent = format(0);
  }, [reduced, format]);
  useEffect(() => {
    if (!inView || reduced || !ref.current) return;
    const el = ref.current;
    const c = animate(0, value, { duration: 1.1, ease: [0.22, 1, 0.36, 1], onUpdate: (v) => (el.textContent = format(v)) });
    return () => c.stop();
  }, [inView, reduced, value, format]);
  return (
    <>
      <span ref={ref} aria-hidden>{format(value)}</span>
      <span className="sr-only">{format(value)}</span>
    </>
  );
}
