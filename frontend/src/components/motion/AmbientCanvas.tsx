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
  hue: "emerald" | "cyan";
}

/**
 * Lightweight, GPU-friendly ambient particle constellation + soft lighting orbs.
 * Automatically pauses when reduced-motion is enabled or when the browser tab is hidden.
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
        vx: (Math.random() - 0.5) * 0.18,
        vy: (Math.random() - 0.5) * 0.18,
        r: 1.1 + Math.random() * 1.6,
        alpha: 0.16 + Math.random() * 0.28,
        hue: i % 3 === 0 ? "cyan" : "emerald",
      }));
    };

    const draw = () => {
      if (document.hidden) {
        raf = requestAnimationFrame(draw);
        return;
      }
      ctx.clearRect(0, 0, width, height);
      const isLight = theme === "light";
      const lineBase = isLight ? "5, 150, 105" : "52, 211, 153";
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
            const a = (1 - d / maxDist) * (isLight ? 0.08 : 0.1);
            ctx.strokeStyle = `rgba(${lineBase}, ${a.toFixed(3)})`;
            ctx.lineWidth = 0.7;
            ctx.beginPath();
            ctx.moveTo(p.x, p.y);
            ctx.lineTo(q.x, q.y);
            ctx.stroke();
          }
        }

        const color =
          p.hue === "cyan"
            ? isLight
              ? `rgba(8, 145, 178, ${(p.alpha * 0.65).toFixed(3)})`
              : `rgba(34, 211, 238, ${p.alpha.toFixed(3)})`
            : isLight
              ? `rgba(5, 150, 105, ${(p.alpha * 0.65).toFixed(3)})`
              : `rgba(52, 211, 153, ${p.alpha.toFixed(3)})`;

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
      {/* Ambient atmospheric light orbs */}
      <div className="absolute -right-40 -top-44 h-[520px] w-[520px] rounded-full bg-accent-500/[0.11] blur-[120px] animate-pulse-glow" />
      <div
        className="absolute -left-44 top-1/4 h-[440px] w-[440px] rounded-full bg-cyanx/[0.08] blur-[110px] animate-pulse-glow"
        style={{ animationDelay: "1.8s" }}
      />
      <div className="absolute bottom-[-160px] left-1/3 h-[420px] w-[520px] rounded-full bg-info/[0.06] blur-[120px]" />
      {/* Subtle architectural pitch grid faded radially */}
      <div
        className="absolute inset-0 pitch-grid opacity-[0.38]"
        style={{
          maskImage: "radial-gradient(ellipse 80% 65% at 50% 0%, black 15%, transparent 78%)",
          WebkitMaskImage: "radial-gradient(ellipse 80% 65% at 50% 0%, black 15%, transparent 78%)",
        }}
      />
      {!reduced && <canvas ref={ref} className="absolute inset-0 opacity-90" />}
    </div>
  );
}
