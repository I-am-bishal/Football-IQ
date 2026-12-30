import type { Config } from "tailwindcss";

/**
 * Football IQ design tokens.
 * Deep navy surfaces, one emerald accent, restrained semantic colours.
 */
const v = (name: string) => `rgb(var(--${name}) / <alpha-value>)`;

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: { 950: v("ink-950"), 900: v("ink-900"), 850: v("ink-850"), 800: v("ink-800"), 700: v("ink-700"), 600: v("ink-600"), 500: v("ink-500") },
        mist: { 100: v("mist-100"), 300: v("mist-300"), 400: v("mist-400"), 500: v("mist-500") },
        accent: { 300: v("accent-300"), 400: v("accent-400"), 500: v("accent-500"), 600: v("accent-600") },
        onaccent: v("on-accent"),
        up: v("up"),
        down: v("down"),
        warn: v("warn"),
        info: v("info"),
      },
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "-apple-system", "Segoe UI", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
      boxShadow: {
        card: "var(--shadow-card)",
        glow: "0 0 0 1px rgb(var(--accent-500) / 0.35), 0 8px 30px -8px rgb(var(--accent-500) / 0.55)",
      },
      keyframes: {
        shimmer: { "100%": { transform: "translateX(100%)" } },
        float: { "0%,100%": { transform: "translateY(0) translateZ(var(--z, 0px))" }, "50%": { transform: "translateY(-10px) translateZ(var(--z, 0px))" } },
        drift: { "0%,100%": { transform: "translate3d(0,0,0) scale(1)" }, "50%": { transform: "translate3d(40px,-30px,0) scale(1.12)" } },
        pop: { "0%": { opacity: "0", transform: "translateY(6px) scale(.96)" }, "100%": { opacity: "1", transform: "none" } },
      },
      animation: { shimmer: "shimmer 1.6s infinite", float: "float 7s ease-in-out infinite", drift: "drift 22s ease-in-out infinite" },
    },
  },
  plugins: [],
} satisfies Config;
