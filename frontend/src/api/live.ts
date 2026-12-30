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

async function get<T>(path: string): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, { headers: { Accept: "application/json" } });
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

async function post<T>(path: string, body: unknown): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, { method: "POST", headers: { Accept: "application/json", "Content-Type": "application/json" }, body: JSON.stringify(body) });
  } catch {
    throw new ApiError("Cannot reach the Football IQ API. Is the backend running?", 0);
  }
  if (!res.ok) {
    let detail: unknown = res.statusText;
    try {
      const j = await res.json();
      detail = j?.detail ?? j?.message ?? detail;
    } catch {
      /* non-JSON error body */
    }
    const text = typeof detail === "string" ? detail : Array.isArray(detail) ? detail.map((d) => d?.msg ?? "").filter(Boolean).join("; ") : "Request failed.";
    throw new ApiError(text || "Request failed.", res.status);
  }
  return (await res.json()) as T;
}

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
  meta: () => get("/meta"),
  prediction: (id) => get(`/players/${id}/prediction`),
  career: (id) => get(`/players/${id}/career`),
  valuationAnalysis: (id) => get(`/players/${id}/valuation-analysis`),
  performance: (id) => get(`/players/${id}/performance`),
  achievements: (id) => get(`/players/${id}/achievements`),
  discovery: (q) =>
    get(`/discovery/valuation-gaps${qs({ direction: q.direction, position: q.position, age_max: q.ageMax, value_max: q.valueMax, min_minutes: q.minMinutes, only_outside_interval: q.onlyOutsideInterval ? "true" : undefined, page: q.page, page_size: q.pageSize })}`),
  scenarios: (id) => get(`/players/${id}/scenarios`),
  assistant: (message) => post("/assistant/query", { message }),
  customPrediction: (body) => post("/predict/custom", body),
  reportUrl: (id) => `${BASE}/players/${id}/report.pdf`,
  filterOptions: () => get("/filters/options"),
  dashboard: (f) => get(`/dashboard/summary${qs(filterParams(f))}`),
  searchPlayers: (q: PlayerQuery) =>
    get(`/players${qs({ ...filterParams(q), sort: q.sort, dir: q.dir, page: q.page, page_size: q.pageSize })}`),
  player: (id) => get(`/players/${id}`),
  compare: (ids, season) => get(`/compare${qs({ ids: ids.join(","), season })}`),
};
