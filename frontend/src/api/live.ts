/**
 * Live adapter: thin REST client for the FastAPI backend (built in Phase 3).
 * Selected with VITE_API_MODE=live. It calls the endpoints planned in the Phase 1
 * architecture; until the backend exists, requests fail and the UI shows its error state.
 */
import type { FootballApi, PlayerFilters, PlayerQuery } from "@/types";
import { ApiError } from "./errors";

const BASE = (import.meta.env.VITE_API_URL as string | undefined) ?? "http://localhost:8000";

function qs(params: Record<string, unknown>): string {
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null && v !== "") sp.set(k, String(v));
  }
  const s = sp.toString();
  return s ? `?${s}` : "";
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, {
      ...init,
      headers: { Accept: "application/json", ...init?.headers },
    });
  } catch {
    throw new ApiError("Cannot reach the Football IQ API. Is the backend running?", 0);
  }
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body?.detail ?? body?.message ?? detail;
    } catch {
      /* non-JSON error body */
    }
    throw new ApiError(typeof detail === "string" ? detail : "Request failed.", res.status);
  }
  return (await res.json()) as T;
}

const get = <T>(path: string) => request<T>(path);
const post = <T>(path: string, body: unknown) =>
  request<T>(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

const filterParams = (f: PlayerFilters) => ({
  q: f.q,
  league: f.leagueId,
  club: f.clubId,
  position: f.position,
  nat: f.nationality,
  age_min: f.ageMin,
  age_max: f.ageMax,
  value_min: f.valueMin,
  value_max: f.valueMax,
});

export const liveApi: FootballApi = {
  filterOptions: () => get("/filters/options"),
  dashboard: (f) => get(`/dashboard/summary${qs(filterParams(f))}`),
  searchPlayers: (q: PlayerQuery) =>
    get(`/players${qs({ ...filterParams(q), sort: q.sort, dir: q.dir, page: q.page, page_size: q.pageSize })}`),
  player: (id) => get(`/players/${id}`),
  compare: (ids, season) => get(`/compare${qs({ ids: ids.join(","), season })}`),
  prediction: (id) => get(`/players/${id}/prediction`),
  scenarios: (id) => get(`/players/${id}/scenarios`),
  discovery: (q) =>
    get(
      `/discovery/valuation-gaps${qs({
        ...filterParams(q),
        direction: q.direction,
        min_minutes: q.minMinutes,
        only_outside_interval: q.onlyOutsideInterval,
        page: q.page,
        page_size: q.pageSize,
      })}`,
    ),
  customPrediction: (input) => post("/predict/custom", input),
  assistant: (message) => post("/assistant/query", { message }),
};
