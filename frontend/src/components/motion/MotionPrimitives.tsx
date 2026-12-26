import { useEffect, useRef, useState, type ReactNode } from "react";
import {
  animate,
  motion,
  useMotionTemplate,
  useMotionValue,
  useReducedMotion,
  useSpring,
  type HTMLMotionProps,
} from "framer-motion";
import { cn } from "@/lib/cn";

export const EASE_PREMIUM = [0.22, 1, 0.36, 1] as const;

/** Smooth page transition wrapper used inside AnimatePresence. */
export function PageTransition({ children, className }: { children: ReactNode; className?: string }) {
  const reduced = useReducedMotion();
  return (
    <motion.div
      className={className}
      initial={reduced ? { opacity: 0 } : { opacity: 0, y: 14, filter: "blur(4px)" }}
      animate={reduced ? { opacity: 1 } : { opacity: 1, y: 0, filter: "blur(0px)" }}
      exit={reduced ? { opacity: 0 } : { opacity: 0, y: -8, filter: "blur(2px)" }}
      transition={{ duration: 0.32, ease: EASE_PREMIUM }}
    >
      {children}
    </motion.div>
  );
}

/** Scroll-triggered reveal for sections and charts. */
export function Reveal({
  children,
  className,
  delay = 0,
  y = 18,
}: {
  children: ReactNode;
  className?: string;
  delay?: number;
  y?: number;
}) {
  const reduced = useReducedMotion();
  return (
    <motion.div
      className={className}
      initial={reduced ? { opacity: 0 } : { opacity: 0, y }}
      whileInView={reduced ? { opacity: 1 } : { opacity: 1, y: 0 }}
      viewport={{ once: true, amount: 0.12 }}
      transition={{ duration: 0.52, delay, ease: EASE_PREMIUM }}
    >
      {children}
    </motion.div>
  );
}

/** Staggered entrance container for grids of KPI cards or list items. */
export function StaggerGrid({ children, className, delay = 0 }: { children: ReactNode; className?: string; delay?: number }) {
  return (
    <motion.div
      className={className}
      initial="hidden"
      whileInView="visible"
      viewport={{ once: true, amount: 0.1 }}
      variants={{
        hidden: {},
        visible: { transition: { staggerChildren: 0.06, delayChildren: delay } },
      }}
    >
      {children}
    </motion.div>
  );
}

export function StaggerItem({ children, className }: { children: ReactNode; className?: string }) {
  const reduced = useReducedMotion();
  return (
    <motion.div
      className={className}
      variants={{
        hidden: reduced ? { opacity: 0 } : { opacity: 0, y: 16, scale: 0.98 },
        visible: reduced
          ? { opacity: 1 }
          : { opacity: 1, y: 0, scale: 1, transition: { duration: 0.45, ease: EASE_PREMIUM } },
      }}
    >
      {children}
    </motion.div>
  );
}

/** Interactive 3D perspective card with spring mouse-follow tilt and specular radial light sheen. */
export function TiltCard({
  children,
  className,
  maxTilt = 6,
  glare = true,
  ...rest
}: Omit<HTMLMotionProps<"div">, "children"> & { children: ReactNode; maxTilt?: number; glare?: boolean }) {
  const reduced = useReducedMotion();
  const ref = useRef<HTMLDivElement>(null);
  const rx = useMotionValue(0);
  const ry = useMotionValue(0);
  const gx = useMotionValue(50);
  const gy = useMotionValue(50);
  const [hovered, setHovered] = useState(false);

  const rotateX = useSpring(rx, { stiffness: 260, damping: 24, mass: 0.6 });
  const rotateY = useSpring(ry, { stiffness: 260, damping: 24, mass: 0.6 });
  const sheen = useMotionTemplate`radial-gradient(360px circle at ${gx}% ${gy}%, rgba(198, 255, 61, 0.11), rgba(57, 213, 232, 0.05) 45%, transparent 68%)`;

  const onMove = (e: React.PointerEvent<HTMLDivElement>) => {
    if (reduced || e.pointerType !== "mouse" || !ref.current) return;
    const rect = ref.current.getBoundingClientRect();
    const px = (e.clientX - rect.left) / rect.width;
    const py = (e.clientY - rect.top) / rect.height;
    ry.set((px - 0.5) * maxTilt * 2);
    rx.set((0.5 - py) * maxTilt * 2);
    gx.set(px * 100);
    gy.set(py * 100);
  };

  const onLeave = () => {
    setHovered(false);
    rx.set(0);
    ry.set(0);
  };

  return (
    <div style={{ perspective: 900 }} className="h-full">
      <motion.div
        ref={ref}
        onPointerEnter={() => setHovered(true)}
        onPointerMove={onMove}
        onPointerLeave={onLeave}
        style={reduced ? undefined : { rotateX, rotateY, transformStyle: "preserve-3d" }}
        className={cn("relative h-full will-change-transform", className)}
        {...rest}
      >
        {glare && !reduced && (
          <motion.div
            aria-hidden
            className="pointer-events-none absolute inset-0 z-10 rounded-[inherit] transition-opacity duration-300"
            style={{ background: sheen, opacity: hovered ? 1 : 0 }}
          />
        )}
        {children}
      </motion.div>
    </div>
  );
}

/** Subtle magnetic hover pull for key CTAs. */
export function Magnetic({
  children,
  className,
  strength = 0.22,
}: {
  children: ReactNode;
  className?: string;
  strength?: number;
}) {
  const reduced = useReducedMotion();
  const ref = useRef<HTMLDivElement>(null);
  const mx = useMotionValue(0);
  const my = useMotionValue(0);
  const x = useSpring(mx, { stiffness: 320, damping: 20, mass: 0.4 });
  const y = useSpring(my, { stiffness: 320, damping: 20, mass: 0.4 });

  const onMove = (e: React.PointerEvent<HTMLDivElement>) => {
    if (reduced || e.pointerType !== "mouse" || !ref.current) return;
    const rect = ref.current.getBoundingClientRect();
    const dx = e.clientX - (rect.left + rect.width / 2);
    const dy = e.clientY - (rect.top + rect.height / 2);
    mx.set(dx * strength);
    my.set(dy * strength);
  };

  return (
    <motion.div
      ref={ref}
      style={reduced ? undefined : { x, y }}
      onPointerMove={onMove}
      onPointerLeave={() => {
        mx.set(0);
        my.set(0);
      }}
      className={cn("inline-flex", className)}
    >
      {children}
    </motion.div>
  );
}

/** Smoothly animates a numeric stat whenever its value mounts or updates. */
export function AnimatedCounter({
  value,
  format,
  duration = 0.9,
}: {
  value: number | undefined;
  format: (n: number) => string;
  duration?: number;
}) {
  const reduced = useReducedMotion();
  const [display, setDisplay] = useState(() => (value == null ? "N/A" : format(value)));
  const prev = useRef(0);

  useEffect(() => {
    if (value == null || !Number.isFinite(value)) {
      setDisplay("N/A");
      return;
    }
    if (reduced) {
      setDisplay(format(value));
      prev.current = value;
      return;
    }
    const ctrl = animate(prev.current, value, {
      duration,
      ease: EASE_PREMIUM,
      onUpdate: (latest) => setDisplay(format(latest)),
    });
    prev.current = value;
    return () => ctrl.stop();
  }, [value, format, duration, reduced]);

  return <span className="tabular">{display}</span>;
}
