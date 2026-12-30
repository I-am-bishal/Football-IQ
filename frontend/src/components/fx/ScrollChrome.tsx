import { useEffect, useState } from "react";
import { motion, useScroll, useSpring } from "framer-motion";

/** Thin reading-progress bar. Transform-only, so it never triggers layout. */
export function ScrollProgress() {
  const { scrollYProgress } = useScroll();
  const scaleX = useSpring(scrollYProgress, { stiffness: 140, damping: 28, restDelta: 0.001 });
  return <motion.div aria-hidden className="pointer-events-none fixed inset-x-0 top-0 z-[60] h-[2px] origin-left bg-gradient-to-r from-accent-500 to-info" style={{ scaleX }} />;
}

/** True once the page has scrolled past a few pixels (one passive listener, cleaned up on unmount). */
export function useScrolled(threshold = 8): boolean {
  const [s, setS] = useState(false);
  useEffect(() => {
    const on = () => setS(window.scrollY > threshold);
    on();
    window.addEventListener("scroll", on, { passive: true });
    return () => window.removeEventListener("scroll", on);
  }, [threshold]);
  return s;
}

/** One delegated listener feeds --mx/--my to the nearest `.spotlight` card, so every card gets a pointer-following glow. */
export function useSpotlightPointer(enabled: boolean): void {
  useEffect(() => {
    if (!enabled) return;
    let raf = 0;
    const on = (e: PointerEvent) => {
      const el = (e.target as HTMLElement | null)?.closest<HTMLElement>(".spotlight");
      if (!el) return;
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(() => {
        const r = el.getBoundingClientRect();
        el.style.setProperty("--mx", `${e.clientX - r.left}px`);
        el.style.setProperty("--my", `${e.clientY - r.top}px`);
      });
    };
    window.addEventListener("pointermove", on, { passive: true });
    return () => {
      window.removeEventListener("pointermove", on);
      cancelAnimationFrame(raf);
    };
  }, [enabled]);
}
