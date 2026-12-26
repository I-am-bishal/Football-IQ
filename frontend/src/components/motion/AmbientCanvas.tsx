import { useEffect, useRef } from "react";
import { useReducedMotion } from "framer-motion";
import { useTheme } from "@/hooks/useTheme";

interface Particle {
  x: number;
  y: number;
  vx: number;
  vy: number;
  r: number;
  alpha: number;
  hue: "volt" | "cyan" | "purple";
}

/**
 * Lightweight, GPU-friendly ambient particle constellation + stadium lighting orbs.
 * Midnight Obsidian + Electric Volt + Ice Cyan + Stadium Purple.
 */
export function AmbientCanvas() {
  const ref = useRef<HTMLCanvasElement>(null);
  const reduced = useReducedMotion();
  const { theme } = useTheme();

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas || reduced) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let raf = 0;
    let width = 0;
    let height = 0;
    const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
    let particles: Particle[] = [];

    const resize = () => {
      width = window.innerWidth;
      height = window.innerHeight;
      canvas.width = Math.floor(width * dpr);
      canvas.height = Math.floor(height * dpr);
      canvas.style.width = `${width}px`;
      canvas.style.height = `${height}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

      const count = width < 768 ? 18 : 34;
      particles = Array.from({ length: count }, (_, i) => ({
        x: Math.random() * width,
        y: Math.random() * height,
        vx: (Math.random() - 0.5) * 0.16,
        vy: (Math.random() - 0.5) * 0.16,
        r: 1.0 + Math.random() * 1.5,
        alpha: 0.14 + Math.random() * 0.24,
        hue: i % 4 === 0 ? "purple" : i % 2 === 0 ? "cyan" : "volt",
      }));
    };

    const draw = () => {
      if (document.hidden) {
        raf = requestAnimationFrame(draw);
        return;
      }
      ctx.clearRect(0, 0, width, height);
      const isLight = theme === "light";
      const lineBase = isLight ? "8, 145, 178" : "57, 213, 232";
      const maxDist = width < 768 ? 100 : 145;

      for (let i = 0; i < particles.length; i++) {
        const p = particles[i];
        p.x += p.vx;
        p.y += p.vy;
        if (p.x < -20) p.x = width + 20;
        if (p.x > width + 20) p.x = -20;
        if (p.y < -20) p.y = height + 20;
        if (p.y > height + 20) p.y = -20;

        for (let j = i + 1; j < particles.length; j++) {
          const q = particles[j];
          const dx = p.x - q.x;
          const dy = p.y - q.y;
          const d = Math.hypot(dx, dy);
          if (d < maxDist) {
            const a = (1 - d / maxDist) * (isLight ? 0.07 : 0.09);
            ctx.strokeStyle = `rgba(${lineBase}, ${a.toFixed(3)})`;
            ctx.lineWidth = 0.7;
            ctx.beginPath();
            ctx.moveTo(p.x, p.y);
            ctx.lineTo(q.x, q.y);
            ctx.stroke();
          }
        }

        const color =
          p.hue === "purple"
            ? isLight
              ? `rgba(109, 74, 255, ${(p.alpha * 0.6).toFixed(3)})`
              : `rgba(155, 123, 255, ${p.alpha.toFixed(3)})`
            : p.hue === "cyan"
              ? isLight
                ? `rgba(8, 145, 178, ${(p.alpha * 0.6).toFixed(3)})`
                : `rgba(57, 213, 232, ${p.alpha.toFixed(3)})`
              : isLight
                ? `rgba(101, 163, 13, ${(p.alpha * 0.6).toFixed(3)})`
                : `rgba(198, 255, 61, ${(p.alpha * 0.85).toFixed(3)})`;

        ctx.fillStyle = color;
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
        ctx.fill();
      }
      raf = requestAnimationFrame(draw);
    };

    resize();
    raf = requestAnimationFrame(draw);
    window.addEventListener("resize", resize);
    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("resize", resize);
    };
  }, [reduced, theme]);

  return (
    <div className="pointer-events-none fixed inset-0 -z-10 overflow-hidden" aria-hidden>
      {/* Stadium floodlight atmospheric orbs */}
      <div className="absolute -right-40 -top-44 h-[520px] w-[520px] rounded-full bg-accent-500/[0.08] blur-[130px] animate-pulse-glow" />
      <div
        className="absolute -left-44 top-1/4 h-[460px] w-[460px] rounded-full bg-cyanx/[0.08] blur-[120px] animate-pulse-glow"
        style={{ animationDelay: "1.8s" }}
      />
      <div className="absolute bottom-[-160px] left-1/3 h-[440px] w-[560px] rounded-full bg-stadium/[0.08] blur-[130px]" />
      {/* Subtle tactical pitch grid faded radially */}
      <div
        className="absolute inset-0 pitch-grid opacity-[0.42]"
        style={{
          maskImage: "radial-gradient(ellipse 80% 65% at 50% 0%, black 15%, transparent 78%)",
          WebkitMaskImage: "radial-gradient(ellipse 80% 65% at 50% 0%, black 15%, transparent 78%)",
        }}
      />
      {!reduced && <canvas ref={ref} className="absolute inset-0 opacity-90" />}
    </div>
  );
}
