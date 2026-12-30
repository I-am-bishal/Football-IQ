import { useReducedMotion } from "framer-motion";
import { useEffect, useState } from "react";

/** True when decorative pointer-driven motion is appropriate: a mouse-like device and no reduced-motion request. */
export function useRichMotion(): boolean {
  const reduced = useReducedMotion();
  const [fine, setFine] = useState(false);
  useEffect(() => {
    const mq = window.matchMedia("(hover: hover) and (pointer: fine)");
    const on = () => setFine(mq.matches);
    on();
    mq.addEventListener("change", on);
    return () => mq.removeEventListener("change", on);
  }, []);
  return fine && !reduced;
}
