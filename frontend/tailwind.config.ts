import type { Config } from "tailwindcss";

/**
 * Football IQ design tokens.
 * Deep navy surfaces, one emerald accent, restrained semantic colours.
 */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          950: "#060a13",
          900: "#0a101c",
          850: "#0d1524",
          800: "#111b2e",
          700: "#1a2740",
          600: "#26364f",
          500: "#3a4b68",
        },
        mist: {
          100: "#e8edf5",
          300: "#a9b6cb",
          400: "#8392ab",
          500: "#64748f",
        },
        accent: {
          300: "#6ee7b7",
          400: "#34d399",
          500: "#10b981",
          600: "#059669",
        },
        up: "#34d399",
        down: "#f87171",
        warn: "#fbbf24",
        info: "#60a5fa",
      },
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "-apple-system", "Segoe UI", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
      boxShadow: {
        card: "0 1px 0 0 rgba(255,255,255,0.03) inset, 0 8px 24px -12px rgba(0,0,0,0.6)",
      },
      keyframes: {
        shimmer: { "100%": { transform: "translateX(100%)" } },
      },
      animation: { shimmer: "shimmer 1.6s infinite" },
    },
  },
  plugins: [],
} satisfies Config;
