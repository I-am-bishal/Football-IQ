import { useEffect, useId, useRef, useState, type ReactNode } from "react";
import { AnimatePresence, motion } from "framer-motion";

/**
 * Accessible dropdown: button with aria-expanded, animated panel, Esc / outside-click to close,
 * arrow-key / Home / End navigation across the `[role^=menuitem]` children, focus returns to the trigger.
 */
export function Menu({ trigger, label, children, width = "w-64" }: { trigger: (p: { open: boolean }) => ReactNode; label: string; children: (close: () => void) => ReactNode; width?: string }) {
  const [open, setOpen] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  const panel = useRef<HTMLDivElement>(null);
  const id = useId();

  const close = (refocus = true) => {
    setOpen(false);
    if (refocus) root.current?.querySelector<HTMLElement>("[data-menu-trigger]")?.focus();
  };

  useEffect(() => {
    if (!open) return;
    const items = () => Array.from(panel.current?.querySelectorAll<HTMLElement>('[role^="menuitem"]:not([disabled])') ?? []);
    items()[0]?.focus();
    const down = (e: PointerEvent) => {
      if (!root.current?.contains(e.target as Node)) setOpen(false);
    };
    const key = (e: KeyboardEvent) => {
      if (e.key === "Escape") return close();
      const list = items();
      const i = list.indexOf(document.activeElement as HTMLElement);
      if (e.key === "ArrowDown") (e.preventDefault(), list[(i + 1) % list.length]?.focus());
      else if (e.key === "ArrowUp") (e.preventDefault(), list[(i - 1 + list.length) % list.length]?.focus());
      else if (e.key === "Home") (e.preventDefault(), list[0]?.focus());
      else if (e.key === "End") (e.preventDefault(), list[list.length - 1]?.focus());
      else if (e.key === "Tab") setOpen(false);
    };
    document.addEventListener("pointerdown", down);
    document.addEventListener("keydown", key);
    return () => {
      document.removeEventListener("pointerdown", down);
      document.removeEventListener("keydown", key);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open]);

  return (
    <div ref={root} className="relative">
      <button type="button" data-menu-trigger aria-haspopup="menu" aria-expanded={open} aria-controls={id} aria-label={label} onClick={() => setOpen((o) => !o)} className="rounded-xl transition-transform active:scale-95">
        {trigger({ open })}
      </button>
      <AnimatePresence>
        {open && (
          <motion.div
            ref={panel}
            id={id}
            role="menu"
            aria-label={label}
            initial={{ opacity: 0, y: -8, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: -6, scale: 0.97 }}
            transition={{ duration: 0.16, ease: [0.22, 1, 0.36, 1] }}
            style={{ transformOrigin: "top right" }}
            className={`glass absolute right-0 top-full z-50 mt-2 ${width} rounded-2xl p-1.5 shadow-2xl`}
          >
            {children(() => close())}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

export const menuItem = "flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-left text-sm text-mist-300 transition-colors hover:bg-ink-700/60 hover:text-mist-100 focus-visible:bg-ink-700/60 focus-visible:ring-0 focus-visible:ring-offset-0";
