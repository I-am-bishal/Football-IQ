import { useCallback, useMemo } from "react";
import { useSearchParams } from "react-router-dom";
import type { PlayerFilters, PositionGroup } from "@/types";

/**
 * Filters live in the URL so views are shareable and the back button behaves.
 * Money is stored in the URL as € millions (valMin / valMax) to keep links readable.
 */
const POSITIONS: PositionGroup[] = ["GK", "DEF", "MID", "FWD"];

const num = (v: string | null): number | undefined => {
  if (v == null || v.trim() === "") return undefined;
  const n = Number(v);
  return Number.isFinite(n) ? n : undefined;
};

const URL_KEY: Record<keyof PlayerFilters, string> = {
  q: "q",
  leagueId: "league",
  clubId: "club",
  position: "pos",
  nationality: "nat",
  ageMin: "ageMin",
  ageMax: "ageMax",
  valueMin: "valMin",
  valueMax: "valMax",
};

export function useUrlFilters() {
  const [params, setParams] = useSearchParams();

  const filters = useMemo<PlayerFilters>(() => {
    const pos = params.get("pos") as PositionGroup | null;
    const valMin = num(params.get("valMin"));
    const valMax = num(params.get("valMax"));
    return {
      q: params.get("q") || undefined,
      leagueId: num(params.get("league")),
      clubId: num(params.get("club")),
      position: pos && POSITIONS.includes(pos) ? pos : undefined,
      nationality: params.get("nat") || undefined,
      ageMin: num(params.get("ageMin")),
      ageMax: num(params.get("ageMax")),
      valueMin: valMin != null ? valMin * 1_000_000 : undefined,
      valueMax: valMax != null ? valMax * 1_000_000 : undefined,
    };
  }, [params]);

  /** Apply a partial filter change; `undefined` clears a key. Resets pagination. */
  const update = useCallback(
    (patch: PlayerFilters) => {
      setParams(
        (prev) => {
          const next = new URLSearchParams(prev);
          for (const key of Object.keys(patch) as (keyof PlayerFilters)[]) {
            const raw = patch[key];
            const urlKey = URL_KEY[key];
            if (raw === undefined || raw === "") {
              next.delete(urlKey);
            } else if (key === "valueMin" || key === "valueMax") {
              next.set(urlKey, String(Number(raw) / 1_000_000));
            } else {
              next.set(urlKey, String(raw));
            }
          }
          next.delete("page");
          return next;
        },
        { replace: true },
      );
    },
    [setParams],
  );

  const reset = useCallback(() => {
    setParams(
      (prev) => {
        const next = new URLSearchParams(prev);
        Object.values(URL_KEY).forEach((k) => next.delete(k));
        next.delete("page");
        return next;
      },
      { replace: true },
    );
  }, [setParams]);

  const activeCount = Object.values(filters).filter((v) => v !== undefined).length;

  return { filters, update, reset, activeCount, params, setParams };
}
