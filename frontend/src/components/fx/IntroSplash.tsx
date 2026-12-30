import { useState } from "react";
import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { Activity } from "lucide-react";

const KEY = "fiq-intro-seen";

/** Short brand reveal, once per browser session. Never blocks input and is skipped for reduced motion. */
export function IntroSplash() {
  const reduced = useReducedMotion();
  const [show, setShow] = useState(() => {
    try {
      return !sessionStorage.getItem(KEY);
    } catch {
      return false;
    }
  });
  if (reduced) return null;
  return (
    <AnimatePresence onExitComplete={() => { try { sessionStorage.setItem(KEY, "1"); } catch { /* storage unavailable */ } }}>
      {show && (
        <motion.div
          aria-hidden
          className="pointer-events-none fixed inset-0 z-[100] flex items-center justify-center bg-ink-950"
          initial={{ opacity: 1 }}
          exit={{ opacity: 0, filter: "blur(8px)", transition: { duration: 0.55, ease: [0.22, 1, 0.36, 1] } }}
          onAnimationComplete={() => undefined}
        >
          <motion.div
            className="flex items-center gap-3 text-mist-100"
            initial={{ opacity: 0, scale: 0.92, filter: "blur(10px)" }}
            animate={{ opacity: 1, scale: 1, filter: "blur(0px)" }}
            transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
            onAnimationComplete={() => window.setTimeout(() => setShow(false), 350)}
          >
            <Activity className="h-7 w-7 text-accent-400" />
            <span className="text-2xl font-semibold tracking-tight">Football IQ</span>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
