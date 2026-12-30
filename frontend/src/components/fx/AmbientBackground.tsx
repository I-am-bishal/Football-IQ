import { useEffect, useRef } from "react";
import { useReducedMotion } from "framer-motion";
import { useTheme } from "@/lib/theme";

/**
 * Page-wide ambient lighting: two slow-drifting colour blobs (pure CSS, transform only) and a light particle
 * network on a canvas. The canvas pauses when the tab is hidden, is capped at 1.5x pixel ratio, uses fewer
 * particles on small screens, and is not drawn at all under prefers-reduced-motion.
 */
export function AmbientBackground() {
  const canvas = useRef<HTMLCanvasElement>(null);
  const reduced = useReducedMotion();
  const theme = useTheme();

  useEffect(() => {
    const el = canvas.current;
    if (!el || reduced) return;
    const ctx = el.getContext("2d");
    if (!ctx) return;

    const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
    let w = 0;
    let h = 0;
    let raf = 0;
    let running = true;
    type P = { x: number; y: number; vx: number; vy: number; r: number };
    let pts: P[] = [];
    const color = () => getComputedStyle(document.documentElement).getPropertyValue("--accent-400").trim().replace(/\s+/g, ",") || "52,211,153";
    let rgb = color();

    const resize = () => {
      w = window.innerWidth;
      h = window.innerHeight;
      el.width = w * dpr;
      el.height = h * dpr;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const n = w < 640 ? 18 : w < 1100 ? 30 : 46;
      pts = Array.from({ length: n }, () => ({ x: Math.random() * w, y: Math.random() * h, vx: (Math.random() - 0.5) * 0.22, vy: (Math.random() - 0.5) * 0.22, r: Math.random() * 1.4 + 0.6 }));
    };
    const alpha = theme === "light" ? 0.3 : 0.5;
    const link = 120;

    const frame = () => {
      if (!running) return;
      ctx.clearRect(0, 0, w, h);
      for (const p of pts) {
        p.x += p.vx;
        p.y += p.vy;
        if (p.x < 0 || p.x > w) p.vx *= -1;
        if (p.y < 0 || p.y > h) p.vy *= -1;
      }
      for (let i = 0; i < pts.length; i++) {
        const a = pts[i];
        ctx.fillStyle = `rgba(${rgb},${alpha})`;
        ctx.beginPath();
        ctx.arc(a.x, a.y, a.r, 0, Math.PI * 2);
        ctx.fill();
        for (let j = i + 1; j < pts.length; j++) {
          const b = pts[j];
          const d = Math.hypot(a.x - b.x, a.y - b.y);
          if (d < link) {
            ctx.strokeStyle = `rgba(${rgb},${(1 - d / link) * 0.16})`;
            ctx.beginPath();
            ctx.moveTo(a.x, a.y);
            ctx.lineTo(b.x, b.y);
            ctx.stroke();
          }
        }
      }
      raf = requestAnimationFrame(frame);
    };
    const onVisibility = () => {
      running = !document.hidden;
      if (running) raf = requestAnimationFrame(frame);
      else cancelAnimationFrame(raf);
    };

    resize();
    rgb = color();
    raf = requestAnimationFrame(frame);
    window.addEventListener("resize", resize);
    document.addEventListener("visibilitychange", onVisibility);
    return () => {
      running = false;
      cancelAnimationFrame(raf);
      window.removeEventListener("resize", resize);
      document.removeEventListener("visibilitychange", onVisibility);
    };
  }, [reduced, theme]);

  return (
    <div aria-hidden className="pointer-events-none fixed inset-0 -z-10 overflow-hidden">
      <div className="absolute -left-40 -top-40 h-[34rem] w-[34rem] animate-drift rounded-full blur-[90px]" style={{ background: "rgb(var(--blob-a))", opacity: "var(--blob-opacity)" }} />
      <div className="absolute -bottom-52 -right-40 h-[38rem] w-[38rem] animate-drift rounded-full blur-[100px] [animation-delay:-11s]" style={{ background: "rgb(var(--blob-b))", opacity: "var(--blob-opacity)" }} />
      <canvas ref={canvas} className="absolute inset-0 h-full w-full" />
    </div>
  );
}
