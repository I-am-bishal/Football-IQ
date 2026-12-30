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
  foot: "Left" | "Right" | "Both" | null; // null = the source does not say
  heightCm: number | null;
  contractExpires: string | null; // ISO date
  /** Latest recorded (not model-estimated) valuation in EUR. */
  currentValue: number;
  /** Date (ISO) of that latest recorded valuation. */
  valuationDate: string;
  /** Change vs. the valuation closest to 12 months earlier, as a ratio (0.25 = +25%). */
  valueChange12m: number | null;
  dataLabel: DataLabel;
  /** Photo URL exactly as imported. Only present when the importer asserted the right to use it. */
  imageUrl?: string | null;
  /** null = unknown */
  shirtNumber?: number | null;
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
  fullName?: string | null;
  nickname?: string | null;
  dateOfBirth?: string | null;
}

// ---- Profile: career, performance, achievements (every block carries its sources) -----------------
export interface SourceRef {
  name: string;
  label: DataLabel;
  url: string | null;
  retrievedAt: string | null;
}
export interface TransferMove {
  date: string;
  fromClub: string | null;
  toClub: string | null;
  /** null = not stated: free, loan and undisclosed are not distinguished by the source. */
  feeEur: number | null;
}
export interface TransferSummary {
  moves: number;
  feesKnown: number;
  highestFeeEur: number | null;
  /** null unless every move has a stated fee */
  totalFeesEur: number | null;
}
export interface ValuePoint {
  date: string;
  value: number;
}
export interface ValuationAnalysis {
  available: boolean;
  pointCount: number;
  first: ValuePoint | null;
  latest: ValuePoint | null;
  peak: ValuePoint | null;
  fromPeakPct: number | null;
  maxDrawdownPct: number | null;
  drawdownFrom: ValuePoint | null;
  drawdownTo: ValuePoint | null;
  oneYearChangePct: number | null;
  threeYearChangePct: number | null;
  annualGrowthPct: number | null;
  byYear: { year: number; value: number; changePct: number | null }[];
  feeVsValue: { date: string; fromClub: string | null; toClub: string | null; feeEur: number; valueEur: number; valueDate: string; ratio: number }[];
  sources: SourceRef[];
  lastUpdated: string | null;
  note: string | null;
}

export interface Career {
  available: boolean;
  summary?: TransferSummary | null;
  transfers: TransferMove[];
  previousClubs: string[];
  currentClub: string;
  contractExpires: string | null;
  sources: SourceRef[];
  note: string | null;
}
export interface SeasonPerformance {
  season: string;
  appearances: number;
  minutes: number;
  goals: number;
  assists: number;
  yellowCards: number | null;
  redCards: number | null;
  cleanSheets: number | null;
  rating: number | null;
}
export interface CompetitionPerformance {
  competition: string;
  appearances: number;
  minutes: number;
  goals: number;
  assists: number;
}
export interface PerformanceTotals {
  appearances: number;
  minutes: number;
  goals: number;
  assists: number;
  yellowCards: number | null;
  redCards: number | null;
  cleanSheets: number | null;
  internationalGoals: number | null;
  averageRating: number | null;
  ratedRows: number;
  totalRows: number;
}
export interface Performance {
  available: boolean;
  firstSeason: string | null;
  lastSeason: string | null;
  totals: PerformanceTotals | null;
  bySeason: SeasonPerformance[];
  byCompetition: CompetitionPerformance[];
  sources: SourceRef[];
  lastUpdated: string | null;
  note: string;
}
export type AchievementCategory =
  | "league_title" | "champions_league" | "domestic_cup" | "international_trophy" | "individual_award"
  | "golden_boot" | "ballon_dor" | "player_of_the_season" | "national_team" | "record";
export interface AchievementItem {
  id: number;
  category: AchievementCategory;
  title: string;
  season: string | null;
  team: string | null;
  count: number;
  detail: string | null;
  referenceUrl: string | null;
  asOf: string;
  source: string | null;
  label: DataLabel;
}
export interface Achievements {
  available: boolean;
  /** count null = nothing recorded for this category in the loaded sources (not zero) */
  categories: { category: AchievementCategory; count: number | null }[];
  items: AchievementItem[];
  sources: SourceRef[];
  lastUpdated: string | null;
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

/** What the database holds, so the UI can show honest provenance banners. */
export interface MetaInfo {
  /** data label -> number of players carrying it */
  labels: Partial<Record<DataLabel, number>>;
  /** latest recorded valuation date (ISO), if any */
  updatedAt: string | null;
  /** attribution for the data behind the labels */
  sources?: DataSourceInfo[];
  /** how much of each kind of data is loaded (absent in the browser-only demo) */
  coverage?: Coverage;
}

export interface Coverage {
  players: number;
  withStatistics: number;
  withTransfers: number;
  withAchievements: number;
  withValuationHistory: number;
  statisticSeasons: number;
  /** server switch: false means no photo URL is ever returned */
  imagesEnabled: boolean;
}

export interface DataSourceInfo {
  name: string;
  label: DataLabel;
  license: string | null;
  url: string | null;
  retrievedAt: string | null;
}

export interface PredictionFactor {
  feature: string;
  label: string;
  /** null when the input was unknown and the model used a typical value */
  value: number | string | null;
  known: boolean;
  /** multiplicative effect on the estimate (1.2 = +20%) */
  effect: number;
  direction: "up" | "down" | "neutral";
}

export interface ModelEstimate {
  variant: "H" | "S";
  variantDescription: string;
  modelVersion: string;
  algo: string;
  dataLabel: "AI_ESTIMATE";
  estimateEur: number;
  lowEur: number;
  highEur: number;
  intervalLevel: number;
  asOf: string | null;
  factors: PredictionFactor[];
  gapPct: number | null;
  recordedWithinInterval: boolean | null;
  trainedOnDemoData: boolean;
  model: {
    testMedianAbsPctError: number | null;
    baselineMedianAbsPctError: number | null;
    baselineDescription: string | null;
    intervalTestCoverage: number | null;
    dataCutoff: string | null;
  };
}

export interface PredictionResult {
  playerId: number;
  recorded: { valueEur: number; date: string } | null;
  estimates: ModelEstimate[];
  limitations: string[];
}

/** Contract implemented by both the demo adapter and the live REST client. */
export interface FootballApi {
  meta(): Promise<MetaInfo>;
  prediction(id: number): Promise<PredictionResult>;
  discovery(q: DiscoveryQuery): Promise<DiscoveryResult>;
  scenarios(id: number): Promise<ScenarioResult>;
  assistant(message: string): Promise<AssistantReply>;
  customPrediction(body: CustomPredictionInput): Promise<CustomPredictionResult>;
  /** Download URL of the PDF report, or null when this adapter cannot produce one. */
  reportUrl(id: number): string | null;
  filterOptions(): Promise<FilterOptions>;
  dashboard(filters: PlayerFilters): Promise<DashboardData>;
  searchPlayers(query: PlayerQuery): Promise<Paged<Player>>;
  player(id: number): Promise<PlayerDetail>;
  career(id: number): Promise<Career>;
  valuationAnalysis(id: number): Promise<ValuationAnalysis>;
  performance(id: number): Promise<Performance>;
  achievements(id: number): Promise<Achievements>;
  compare(ids: number[], season: string): Promise<CompareResult>;
}

// ---- Phase 5: discovery, scenarios, assistant, custom prediction -------------------------------

export interface DiscoveryQuery {
  direction: "under" | "over";
  position?: PositionGroup;
  ageMax?: number;
  valueMax?: number;
  minMinutes?: number;
  onlyOutsideInterval?: boolean;
  page: number;
  pageSize: number;
}

export interface DiscoveryRow {
  player: Player;
  recordedEur: number;
  estimateEur: number;
  lowEur: number;
  highEur: number;
  /** ln(estimate / recorded) from the stats-only model */
  ves: number;
  gapPct: number;
  outsideInterval: boolean;
}

export interface DiscoveryResult {
  available: boolean;
  direction: "under" | "over";
  rows: DiscoveryRow[];
  total: number;
  modelVersion: string | null;
  trainedOnDemoData: boolean;
  asOf: string | null;
  method: string;
  caveats: string[];
}

export interface ScenarioCell {
  yearsAhead: number;
  performanceChange: number;
  age: number;
  estimateEur: number;
  lowEur: number;
  highEur: number;
}

export interface ScenarioResult {
  playerId: number;
  available: boolean;
  baselineEur: number | null;
  performanceChanges: number[];
  years: number[];
  cells: ScenarioCell[];
  modelVersion: string | null;
  trainedOnDemoData: boolean;
  method: string;
  caveats: string[];
}

export interface AssistantPlayer {
  player: Player;
  recordedEur: number;
  estimateEur: number | null;
  lowEur: number | null;
  highEur: number | null;
  ves: number | null;
}

export interface AssistantReply {
  intent: string;
  answer: string;
  players: AssistantPlayer[];
  filtersUsed: Record<string, string | number>;
  caveats: string[];
  suggestions: string[];
  compareIds: number[] | null;
  kind: "rule_based";
}

export interface CustomPredictionInput {
  age: number;
  positionGroup: PositionGroup;
  subPosition?: string;
  league?: string;
  minutes?: number;
  passPct?: number;
  goalsP90?: number;
  assistsP90?: number;
  xgP90?: number;
  xaP90?: number;
  keyPassesP90?: number;
  tacklesP90?: number;
  interceptionsP90?: number;
}

export interface CustomPredictionResult {
  dataLabel: "AI_ESTIMATE";
  hypothetical: true;
  estimateEur: number;
  lowEur: number;
  highEur: number;
  intervalLevel: number;
  factors: PredictionFactor[];
  modelVersion: string;
  trainedOnDemoData: boolean;
  assumptions: string[];
}
