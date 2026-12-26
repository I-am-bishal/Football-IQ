import { createContext, useContext, useEffect, useState, type ReactNode } from "react";

export type Theme = "dark" | "light";

interface ThemeCtx {
  theme: Theme;
  toggle: () => void;
  setTheme: (t: Theme) => void;
}

const Context = createContext<ThemeCtx>({ theme: "dark", toggle: () => {}, setTheme: () => {} });

export function ThemeProvider({ children }: { children: ReactNode }) {
  const [theme, setTheme] = useState<Theme>(() => {
    try {
      return localStorage.getItem("footballiq-theme") === "light" ? "light" : "dark";
    } catch {
      return "dark";
    }
  });

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", theme === "light" ? "#f4f7fb" : "#04070f");
    try {
      localStorage.setItem("footballiq-theme", theme);
    } catch {
      /* ignore storage errors */
    }
  }, [theme]);

  const toggle = () => setTheme((cur) => (cur === "dark" ? "light" : "dark"));

  return <Context.Provider value={{ theme, toggle, setTheme }}>{children}</Context.Provider>;
}

export const useTheme = () => useContext(Context);
