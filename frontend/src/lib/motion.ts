/** One motion language for the whole app: shared easing, durations and reusable variants. */
import type { Transition, Variants } from "framer-motion";

export const EASE = [0.22, 1, 0.36, 1] as const; // smooth decelerate, no overshoot
export const DURATION = { fast: 0.18, base: 0.4, slow: 0.7 } as const;

export const enter: Transition = { duration: DURATION.base, ease: EASE };

/** Route / section entrance: fade, rise slightly and settle from a hair under full size. */
export const pageVariants: Variants = {
  hidden: { opacity: 0, y: 14, scale: 0.992 },
  show: { opacity: 1, y: 0, scale: 1, transition: enter },
};

export const staggerParent = (gap = 0.06): Variants => ({ hidden: {}, show: { transition: { staggerChildren: gap } } });
export const fadeUp: Variants = { hidden: { opacity: 0, y: 16 }, show: { opacity: 1, y: 0, transition: enter } };
