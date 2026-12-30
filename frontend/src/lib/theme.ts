/** Light/dark theme. Dark is the default; the choice is remembered per browser. index.html applies it before first paint. */
import { useSyncExternalStore } from "react";

export type Theme = "dark" | "light";
const KEY = "footballiq.theme";

function read(): Theme {
  try {
    const s = localStorage.getItem(KEY);
    if (s === "light" || s === "dark") return s;
  } catch {
    /* storage unavailable */
  }
  return "dark";
}

let theme: Theme = read();
const listeners = new Set<() => void>();

function apply() {
  document.documentElement.dataset.theme = theme;
}
apply();

export function setTheme(t: Theme) {
  theme = t;
  try {
    localStorage.setItem(KEY, t);
  } catch {
    /* ignore */
  }
  apply();
  listeners.forEach((l) => l());
}

export function useTheme(): Theme {
  return useSyncExternalStore(
    (l) => {
      listeners.add(l);
      return () => void listeners.delete(l);
    },
    () => theme,
  );
}
