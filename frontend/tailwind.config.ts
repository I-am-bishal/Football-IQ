import type { Config } from "tailwindcss";

/**
 * Football IQ design tokens.
 * Driven by RGB CSS variables in src/index.css so dark & light modes
 * support Tailwind opacity modifiers (e.g. bg-ink-850/70) cleanly.
 */
const rgb = (name: string) => `rgb(var(${name}) / <alpha-value>)`;

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          950: rgb("--ink-950"),
          900: rgb("--ink-900"),
          850: rgb("--ink-850"),
          800: rgb("--ink-800"),
          700: rgb("--ink-700"),
          600: rgb("--ink-600"),
          500: rgb("--ink-500"),
        },
        mist: {
          100: rgb("--mist-100"),
          300: rgb("--mist-300"),
          400: rgb("--mist-400"),
          500: rgb("--mist-500"),
        },
        accent: {
          300: rgb("--accent-300"),
          400: rgb("--accent-400"),
          500: rgb("--accent-500"),
          600: rgb("--accent-600"),
        },
        cyanx: rgb("--cyanx"),
        up: rgb("--up"),
        down: rgb("--down"),
        warn: rgb("--warn"),
        info: rgb("--info"),
      },
      fontFamily: {
        display: ["'Plus Jakarta Sans'", "Inter", "ui-sans-serif", "system-ui", "sans-serif"],
        sans: ["Inter", "ui-sans-serif", "system-ui", "-apple-system", "Segoe UI", "sans-serif"],
        mono: ["'JetBrains Mono'", "ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
      boxShadow: {
        card: "var(--shadow-card)",
        glass: "var(--shadow-glass)",
        glow: "var(--shadow-glow)",
      },
      keyframes: {
        shimmer: { "100%": { transform: "translateX(100%)" } },
        float: {
          "0%, 100%": { transform: "translate3d(0, 0, 0)" },
          "50%": { transform: "translate3d(0, -10px, 0)" },
        },
        "float-slow": {
          "0%, 100%": { transform: "translate3d(0, 0, 0) rotate(0deg)" },
          "50%": { transform: "translate3d(0, -14px, 0) rotate(1.5deg)" },
        },
        "pulse-glow": {
          "0%, 100%": { opacity: "0.45", transform: "scale(1)" },
          "50%": { opacity: "0.85", transform: "scale(1.06)" },
        },
        "border-spin": {
          "0%": { "--border-angle": "0deg" } as Record<string, string>,
          "100%": { "--border-angle": "360deg" } as Record<string, string>,
        },
      },
      animation: {
        shimmer: "shimmer 1.6s cubic-bezier(0.4, 0, 0.2, 1) infinite",
        float: "float 6s ease-in-out infinite",
        "float-slow": "float-slow 9s ease-in-out infinite",
        "pulse-glow": "pulse-glow 5s ease-in-out infinite",
      },
    },
  },
  plugins: [],
} satisfies Config;
