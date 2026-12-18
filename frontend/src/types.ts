/**
 * Shared API contract types.
 * The FastAPI backend (Phase 3) must return these shapes; the demo adapter
 * implements the same interface so screens never know which one they talk to.
 */

/** Provenance of every row, always surfaced in the UI. */
export type DataLabel = "VERIFIED_API" | "HISTORICAL_DATASET" | "DEMO" | "AI_ESTIMATE";

export type PositionGroup = "GK" | "DEF" | "MID" | "FWD";

export interface Player {
  id: number;
  name: string;
  age: number;
  nationality: string;
  position: string; // e.g. "Centre-Back"
  positionGroup: PositionGroup;
  clubId: number;
  club: string;
  leagueId: number;
  league: string;
  foot: "Left" | "Right" | "Both";
  heightCm: number;
  contractExpires: string | null; // ISO date
  /** Latest recorded (not model-estimated) valuation in EUR. */
  currentValue: number;
  /** Date (ISO) of that latest recorded valuation. */
  valuationDate: string;
  /** Change vs. the valuation closest to 12 months earlier, as a ratio (0.25 = +25%). */
  valueChange12m: number | null;
  dataLabel: DataLabel;
}

export interface SeasonStat {
  season: string; // "2025/26"
  club: string;
  appearances: number;
  minutes: number;
  goals: number;
  assists: number;
  /** null = not available in the source (never shown as zero). */
  xg: number | null;
  xa: number | null;
  keyPasses: number | null;
  passPct: number | null;
  tackles: number | null;
  interceptions: number | null;
}

export interface Valuation {
  date: string; // ISO
  value: number; // EUR
}

export interface PlayerDetail extends Player {
  stats: SeasonStat[];
  valuations: Valuation[];
}

export interface FilterOptions {
  leagues: { id: number; name: string }[];
  clubs: { id: number; name: string; leagueId: number }[];
  positions: { value: PositionGroup; label: string }[];
  nationalities: string[];
  seasons: string[];
  maxValue: number;
}

export interface PlayerFilters {
  q?: string;
  leagueId?: number;
  clubId?: number;
  position?: PositionGroup;
  nationality?: string;
  ageMin?: number;
  ageMax?: number;
  valueMin?: number;
  valueMax?: number;
}

export type PlayerSortKey = "name" | "age" | "currentValue" | "valueChange12m";

export interface PlayerQuery extends PlayerFilters {
  sort?: PlayerSortKey;
  dir?: "asc" | "desc";
  page?: number;
  pageSize?: number;
}

export interface Paged<T> {
  items: T[];
  total: number;
  page: number;
  pageSize: number;
}

export interface BucketPoint {
  label: string;
  count?: number;
  value?: number;
}

export interface DashboardData {
  dataLabel: DataLabel;
  updatedAt: string;
  kpis: {
    players: number;
    leagues: number;
    avgValue: number;
    medianValue: number;
  };
  mostValuable: Player[];
  risers: Player[];
  fallers: Player[];
  youngTalents: Player[];
  recentlyUpdated: Player[];
  distribution: { label: string; count: number }[];
  ageValue: { id: number; name: string; age: number; value: number; group: PositionGroup }[];
  leagueValue: { league: string; avgValue: number; totalValue: number; players: number }[];
  positionValue: { position: string; avgValue: number; players: number }[];
  trend: { date: string; avgValue: number }[];
}

export interface RadarMetric {
  key: string;
  label: string;
}

export interface CompareRow {
  player: Player;
  season: string;
  minutes: number;
  lowSample: boolean; // < 450 minutes
  stat: SeasonStat | null;
  per90: Record<string, number | null>;
  /** Percentile 0-100 vs. same-position-group players with >= 900 minutes. */
  percentile: Record<string, number | null>;
  /** Std-dev of goals+assists per 90 across seasons; lower = more consistent. */
  consistency: number | null;
  /** Value-for-money: contribution per 90 per EUR million (null if not computable). */
  valueForMoney: number | null;
}

export interface CompareResult {
  season: string;
  metrics: RadarMetric[];
  rows: CompareRow[];
}

/** Contract implemented by both the demo adapter and the live REST client. */
export interface FootballApi {
  filterOptions(): Promise<FilterOptions>;
  dashboard(filters: PlayerFilters): Promise<DashboardData>;
  searchPlayers(query: PlayerQuery): Promise<Paged<Player>>;
  player(id: number): Promise<PlayerDetail>;
  compare(ids: number[], season: string): Promise<CompareResult>;
}
