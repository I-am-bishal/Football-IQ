/** Formatting helpers shared across screens. */

export function formatEur(value: number | null | undefined, compact = true): string {
  if (value == null || Number.isNaN(value)) return "N/A";
  if (!compact) return `€${Math.round(value).toLocaleString("en-GB")}`;
  const abs = Math.abs(value);
  if (abs >= 1_000_000_000) return `€${(value / 1_000_000_000).toFixed(2)}bn`;
  if (abs >= 1_000_000) {
    const m = value / 1_000_000;
    return `€${m >= 100 ? m.toFixed(0) : m.toFixed(1).replace(/\.0$/, "")}M`;
  }
  if (abs >= 1_000) return `€${Math.round(value / 1_000)}k`;
  return `€${Math.round(value)}`;
}

export function formatPct(ratio: number | null | undefined, digits = 0): string {
  if (ratio == null || Number.isNaN(ratio)) return "N/A";
  const v = ratio * 100;
  return `${v > 0 ? "+" : ""}${v.toFixed(digits)}%`;
}

export function formatNum(value: number | null | undefined, digits = 0): string {
  if (value == null || Number.isNaN(value)) return "N/A";
  return value.toLocaleString("en-GB", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return "N/A";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "N/A";
  return d.toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
}

export function formatMonth(iso: string): string {
  const d = new Date(iso);
  return d.toLocaleDateString("en-GB", { month: "short", year: "2-digit" });
}
