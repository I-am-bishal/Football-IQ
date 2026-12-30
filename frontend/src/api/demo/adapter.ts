/**
 * Demo adapter: implements the FootballApi contract on top of the synthetic
 * DEMO dataset. Every computation here (filters, percentiles, per-90 maths)
 * is real; only the underlying rows are synthetic.
 */
import type { ValuationAnalysis,
  Achievements,
  Career,
  Performance,
  CompareResult,
  CompareRow,
  DashboardData,
  FilterOptions,
  FootballApi,
  MetaInfo,
  PredictionResult,
  DiscoveryQuery,
  DiscoveryResult,
  ScenarioResult,
  AssistantReply,
  CustomPredictionResult,
  Paged,
  Player,
  PlayerDetail,
  PlayerFilters,
  PlayerQuery,
  PositionGroup,
  RadarMetric,
  SeasonStat,
} from "@/types";
import { ApiError } from "../errors";
import { AS_OF, SEASONS, buildDemoDataset, type PlayerRecord } from "./generate";

const delay = (ms = 160) => new Promise<void>((res) => setTimeout(res, ms + Math.random() * 120));

export const POSITION_LABELS: Record<PositionGroup, string> = {
  GK: "Goalkeepers",
  DEF: "Defenders",
  MID: "Midfielders",
  FWD: "Forwards",
};

export const RADAR_METRICS: RadarMetric[] = [
  { key: "goals90", label: "Goals" },
  { key: "assists90", label: "Assists" },
  { key: "xg90", label: "xG" },
  { key: "xa90", label: "xA" },
  { key: "keyPasses90", label: "Key passes" },
  { key: "passPct", label: "Pass %" },
  { key: "tackles90", label: "Tackles" },
  { key: "interceptions90", label: "Interceptions" },
];

function median(values: number[]): number {
  if (!values.length) return 0;
  const s = [...values].sort((a, b) => a - b);
  const m = Math.floor(s.length / 2);
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
}

function applyFilters(records: PlayerRecord[], f: PlayerFilters): PlayerRecord[] {
  const q = f.q?.trim().toLowerCase();
  return records.filter(({ player: p }) => {
    if (q && !(p.name.toLowerCase().includes(q) || p.club.toLowerCase().includes(q))) return false;
    if (f.leagueId != null && p.leagueId !== f.leagueId) return false;
    if (f.clubId != null && p.clubId !== f.clubId) return false;
    if (f.position && p.positionGroup !== f.position) return false;
    if (f.nationality && p.nationality !== f.nationality) return false;
    if (f.ageMin != null && p.age < f.ageMin) return false;
    if (f.ageMax != null && p.age > f.ageMax) return false;
    if (f.valueMin != null && p.currentValue < f.valueMin) return false;
    if (f.valueMax != null && p.currentValue > f.valueMax) return false;
    return true;
  });
}

const BUCKETS: { label: string; max: number }[] = [
  { label: "<€1M", max: 1e6 },
  { label: "€1–5M", max: 5e6 },
  { label: "€5–10M", max: 10e6 },
  { label: "€10–25M", max: 25e6 },
  { label: "€25–50M", max: 50e6 },
  { label: "€50–100M", max: 100e6 },
  { label: "€100M+", max: Infinity },
];

const top = (players: Player[], by: (p: Player) => number, n: number, dir: 1 | -1 = -1) =>
  [...players].sort((a, b) => dir * (by(a) - by(b))).slice(0, n);

// ---------- per-90 helpers (comparison center) ----------
const per90 = (total: number | null, minutes: number) => (total == null || minutes <= 0 ? null : (total / minutes) * 90);

function metricValue(s: SeasonStat, key: string): number | null {
  switch (key) {
    case "goals90": return per90(s.goals, s.minutes);
    case "assists90": return per90(s.assists, s.minutes);
    case "xg90": return per90(s.xg, s.minutes);
    case "xa90": return per90(s.xa, s.minutes);
    case "keyPasses90": return per90(s.keyPasses, s.minutes);
    case "passPct": return s.passPct;
    case "tackles90": return per90(s.tackles, s.minutes);
    case "interceptions90": return per90(s.interceptions, s.minutes);
    default: return null;
  }
}

const poolCache = new Map<string, number[]>();
/** Sorted metric values for players of a position group with >= 900 minutes in a season. */
function pool(season: string, group: PositionGroup, key: string): number[] {
  const ck = `${season}|${group}|${key}`;
  const hit = poolCache.get(ck);
  if (hit) return hit;
  const vals: number[] = [];
  for (const { player, stats } of buildDemoDataset().records) {
    if (player.positionGroup !== group) continue;
    const s = stats.find((x) => x.season === season);
    if (!s || s.minutes < 900) continue;
    const v = metricValue(s, key);
    if (v != null) vals.push(v);
  }
  vals.sort((a, b) => a - b);
  poolCache.set(ck, vals);
  return vals;
}

function percentile(sorted: number[], v: number): number | null {
  if (sorted.length < 10) return null; // too small a peer group to be meaningful
  let less = 0;
  let equal = 0;
  for (const x of sorted) {
    if (x < v) less++;
    else if (x === v) equal++;
  }
  return Math.round(((less + equal / 2) / sorted.length) * 100);
}

function consistency(stats: SeasonStat[]): number | null {
  const xs = stats.filter((s) => s.minutes >= 450).map((s) => ((s.goals + s.assists) / s.minutes) * 90);
  if (xs.length < 2) return null;
  const mean = xs.reduce((a, b) => a + b, 0) / xs.length;
  return Math.sqrt(xs.reduce((a, b) => a + (b - mean) ** 2, 0) / xs.length);
}

function find(id: number): PlayerRecord {
  const rec = buildDemoDataset().records.find((r) => r.player.id === id);
  if (!rec) throw new ApiError(`Player ${id} was not found.`, 404);
  return rec;
}

const NO_MODEL = "This browser-only demo has no trained model. Run the backend (VITE_API_MODE=live) to use model features.";

export const demoApi: FootballApi = {
  async meta(): Promise<MetaInfo> {
    await delay(30);
    return {
      labels: { DEMO: buildDemoDataset().records.length },
      updatedAt: AS_OF,
      sources: [{ name: "Football IQ synthetic demo dataset", label: "DEMO", license: "Synthetic data generated by this project. No third-party rights.", url: null, retrievedAt: null }],
    };
  },

  async discovery(q: DiscoveryQuery): Promise<DiscoveryResult> {
    await delay(30);
    return { available: false, direction: q.direction, rows: [], total: 0, modelVersion: null, trainedOnDemoData: false, asOf: null, method: "", caveats: [NO_MODEL] };
  },
  async scenarios(id: number): Promise<ScenarioResult> {
    await delay(30);
    return { playerId: id, available: false, baselineEur: null, performanceChanges: [], years: [], cells: [], modelVersion: null, trainedOnDemoData: false, method: "", caveats: [NO_MODEL] };
  },
  async assistant(): Promise<AssistantReply> {
    await delay(30);
    return { intent: "help", answer: NO_MODEL + " The assistant answers from live database results, so it is unavailable here.", players: [], filtersUsed: {}, caveats: [], suggestions: [], compareIds: null, kind: "rule_based" };
  },
  async customPrediction(): Promise<CustomPredictionResult> {
    throw new ApiError(NO_MODEL, 503);
  },
  reportUrl: () => null,

  // The demo dataset is synthetic and has no career, per-competition or trophy records, and none are invented here.
  async career(id: number): Promise<Career> {
    const p = await this.player(id);
    return { available: false, transfers: [], previousClubs: [], currentClub: p.club, contractExpires: p.contractExpires, sources: [], note: "The browser-only demo has no transfer history." };
  },
  async valuationAnalysis(): Promise<ValuationAnalysis> {
    return { available: false, pointCount: 0, first: null, latest: null, peak: null, fromPeakPct: null, maxDrawdownPct: null, drawdownFrom: null, drawdownTo: null, oneYearChangePct: null, threeYearChangePct: null, annualGrowthPct: null, byYear: [], feeVsValue: [], sources: [], lastUpdated: null, note: "The browser-only demo has no valuation analysis." };
  },
  async performance(): Promise<Performance> {
    return { available: false, firstSeason: null, lastSeason: null, totals: null, bySeason: [], byCompetition: [], sources: [], lastUpdated: null, note: "The browser-only demo has no career statistics." };
  },
  async achievements(): Promise<Achievements> {
    const cats = ["league_title", "champions_league", "domestic_cup", "international_trophy", "individual_award", "golden_boot", "ballon_dor", "player_of_the_season", "national_team", "record"] as const;
    return { available: false, categories: cats.map((category) => ({ category, count: null })), items: [], sources: [], lastUpdated: null };
  },

  /** The browser-only demo has no trained model, so it honestly reports none instead of inventing numbers. */
  async prediction(id: number): Promise<PredictionResult> {
    await delay(30);
    find(id);
    return { playerId: id, recorded: null, estimates: [], limitations: ["Model estimates need the live API. This browser-only demo does not include a trained model."] };
  },

  async filterOptions(): Promise<FilterOptions> {
    await delay(60);
    const ds = buildDemoDataset();
    return {
      leagues: ds.leagues.map((l) => ({ id: l.id, name: l.name })),
      clubs: ds.clubs.map((c) => ({ id: c.id, name: c.name, leagueId: c.leagueId })),
      positions: (Object.keys(POSITION_LABELS) as PositionGroup[]).map((value) => ({ value, label: POSITION_LABELS[value] })),
      nationalities: [...new Set(ds.records.map((r) => r.player.nationality))].sort(),
      seasons: SEASONS,
      maxValue: Math.max(...ds.records.map((r) => r.player.currentValue)),
    };
  },

  async dashboard(filters: PlayerFilters): Promise<DashboardData> {
    await delay();
    const recs = applyFilters(buildDemoDataset().records, filters);
    const players = recs.map((r) => r.player);
    const values = players.map((p) => p.currentValue);
    const movers = players.filter((p) => p.valueChange12m != null && p.currentValue >= 1_000_000);

    const distribution = BUCKETS.map((b, i) => {
      const lo = i === 0 ? 0 : BUCKETS[i - 1].max;
      return { label: b.label, count: values.filter((v) => v >= lo && v < b.max).length };
    });

    const byLeague = new Map<string, number[]>();
    const byPos = new Map<PositionGroup, number[]>();
    for (const p of players) {
      byLeague.set(p.league, [...(byLeague.get(p.league) ?? []), p.currentValue]);
      byPos.set(p.positionGroup, [...(byPos.get(p.positionGroup) ?? []), p.currentValue]);
    }

    // Trend: mean recorded value among players that have a valuation at each date.
    const byDate = new Map<string, number[]>();
    for (const r of recs) {
      for (let i = 0; i < r.valuations.length; i++) {
        const isLatest = i === r.valuations.length - 1;
        const key = isLatest ? AS_OF : r.valuations[i].date;
        byDate.set(key, [...(byDate.get(key) ?? []), r.valuations[i].value]);
      }
    }
    const trend = [...byDate.entries()]
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([date, vs]) => ({ date, avgValue: vs.reduce((a, b) => a + b, 0) / vs.length }));

    return {
      dataLabel: "DEMO",
      updatedAt: AS_OF,
      kpis: {
        players: players.length,
        leagues: new Set(players.map((p) => p.leagueId)).size,
        avgValue: values.length ? values.reduce((a, b) => a + b, 0) / values.length : 0,
        medianValue: median(values),
      },
      mostValuable: top(players, (p) => p.currentValue, 6),
      risers: top(movers, (p) => p.valueChange12m!, 6),
      fallers: top(movers, (p) => p.valueChange12m!, 6, 1),
      youngTalents: top(movers.filter((p) => p.age <= 21), (p) => p.valueChange12m!, 6),
      recentlyUpdated: top(players, (p) => new Date(p.valuationDate).getTime(), 6),
      distribution,
      ageValue: players.map((p) => ({ id: p.id, name: p.name, age: p.age, value: p.currentValue, group: p.positionGroup })),
      leagueValue: [...byLeague.entries()].map(([league, vs]) => ({
        league,
        avgValue: vs.reduce((a, b) => a + b, 0) / vs.length,
        totalValue: vs.reduce((a, b) => a + b, 0),
        players: vs.length,
      })),
      positionValue: [...byPos.entries()].map(([g, vs]) => ({
        position: POSITION_LABELS[g],
        avgValue: vs.reduce((a, b) => a + b, 0) / vs.length,
        players: vs.length,
      })),
      trend,
    };
  },

  async searchPlayers(query: PlayerQuery): Promise<Paged<Player>> {
    await delay(120);
    const { sort = "currentValue", dir = "desc", page = 1, pageSize = 20 } = query;
    const rows = applyFilters(buildDemoDataset().records, query).map((r) => r.player);
    const sign = dir === "asc" ? 1 : -1;
    rows.sort((a, b) => {
      if (sort === "name") return sign * a.name.localeCompare(b.name);
      const av = a[sort];
      const bv = b[sort];
      if (av == null && bv == null) return 0;
      if (av == null) return 1; // nulls always last
      if (bv == null) return -1;
      return sign * ((av as number) - (bv as number));
    });
    const start = (page - 1) * pageSize;
    return { items: rows.slice(start, start + pageSize), total: rows.length, page, pageSize };
  },

  async player(id: number): Promise<PlayerDetail> {
    await delay();
    const { player, stats, valuations } = find(id);
    return { ...player, stats: [...stats].reverse(), valuations };
  },

  async compare(ids: number[], season: string): Promise<CompareResult> {
    await delay();
    // The API accepts 1-4 players (a single player returns their own percentiles for the
    // profile radar). The Compare screen itself enforces the 2-4 rule.
    if (ids.length < 1 || ids.length > 4) throw new ApiError("Select between 1 and 4 players.", 422);
    if (!SEASONS.includes(season)) throw new ApiError(`Unknown season ${season}.`, 422);
    const rows: CompareRow[] = ids.map((id) => {
      const { player, stats } = find(id);
      const stat = stats.find((s) => s.season === season) ?? null;
      const p90: Record<string, number | null> = {};
      const pct: Record<string, number | null> = {};
      for (const m of RADAR_METRICS) {
        const v = stat ? metricValue(stat, m.key) : null;
        p90[m.key] = v;
        pct[m.key] = v == null ? null : percentile(pool(season, player.positionGroup, m.key), v);
      }
      const minutes = stat?.minutes ?? 0;
      const contribution = stat && minutes >= 450 ? ((stat.goals + stat.assists) / minutes) * 90 : null;
      return {
        player,
        season,
        minutes,
        lowSample: minutes < 450,
        stat,
        per90: p90,
        percentile: pct,
        consistency: consistency(stats),
        valueForMoney: contribution == null ? null : contribution / (player.currentValue / 1e6),
      };
    });
    return { season, metrics: RADAR_METRICS, rows };
  },
};
