/**
 * DEMO dataset generator.
 *
 * Everything produced here is SYNTHETIC: fictional players with made-up names
 * playing for fictional clubs. It exists only so the UI can be exercised before the
 * real ingestion pipeline (Phase 4) is connected. Every row is labelled "DEMO"
 * and the UI shows a persistent banner. None of it describes real people.
 *
 * Generation is seeded, so the dataset is identical on every load.
 */
import type { Player, PositionGroup, SeasonStat, Valuation } from "@/types";

export const AS_OF = "2026-12-01";
export const SEASONS = ["2022/23", "2023/24", "2024/25", "2025/26", "2026/27"];

export interface DemoLeague {
  id: number;
  name: string;
  country: string;
  strength: number;
}
export interface DemoClub {
  id: number;
  name: string;
  leagueId: number;
  strength: number;
}
export interface PlayerRecord {
  player: Player;
  stats: SeasonStat[];
  valuations: Valuation[];
}
export interface DemoDataset {
  leagues: DemoLeague[];
  clubs: DemoClub[];
  records: PlayerRecord[];
}

// ---------- seeded randomness ----------
function mulberry32(seed: number) {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

type Rng = () => number;
const normal = (r: Rng) => {
  const u = Math.max(r(), 1e-9);
  return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * r());
};
const pick = <T,>(r: Rng, arr: readonly T[]): T => arr[Math.floor(r() * arr.length)];
const clamp = (v: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, v));
function poisson(r: Rng, lambda: number): number {
  if (lambda <= 0) return 0;
  if (lambda > 30) return Math.max(0, Math.round(lambda + Math.sqrt(lambda) * normal(r)));
  const L = Math.exp(-lambda);
  let k = 0;
  let p = 1;
  do {
    k++;
    p *= r();
  } while (p > L);
  return k - 1;
}

// ---------- reference data ----------
const LEAGUES: DemoLeague[] = [
  { id: 1, name: "Premier League", country: "England", strength: 0.55 },
  { id: 2, name: "La Liga", country: "Spain", strength: 0.45 },
  { id: 3, name: "Bundesliga", country: "Germany", strength: 0.4 },
  { id: 4, name: "Serie A", country: "Italy", strength: 0.35 },
  { id: 5, name: "Ligue 1", country: "France", strength: 0.2 },
];

// Fictional clubs (6 per league).
const CLUB_NAMES = [
  "Northgate FC", "Kingsmoor United", "Harbour Athletic", "Stonebridge Town", "Eastvale Rovers", "Redfield City",
  "Marenco CF", "Alvera Sporting", "Costa Brava Deportivo", "Torremar FC", "Valdoro Atlético", "Sierra Nova CF",
  "Falkenberg SV", "Rheinau 04", "Nordhafen FC", "Alsterbach United", "Waldmark SC", "Brandt Union",
  "Calvaro 1910", "Portovia FC", "Lombardi Calcio", "San Ferro AC", "Montefiore United", "Adriatica SC",
  "Lumière Olympique", "Bastide FC", "Rivage Sportif", "Montclair AS", "Garonne United", "Vauclair FC",
];

const FIRST_NAMES = [
  "Adam", "Luca", "Mateo", "Jonas", "Elias", "Noah", "Hugo", "Leon", "Marco", "Daniel", "Samuel", "Felix",
  "Tomas", "Rafael", "Viktor", "Andre", "Kai", "Oscar", "Nico", "Pablo", "Ivan", "Emil", "Jorge", "Sami",
  "Theo", "Yusuf", "Mikael", "Lars", "Diego", "Karim", "Ruben", "Anton", "Idris", "Joel", "Bruno", "Declan",
];
const NAME_A = ["Bel", "Cor", "Dra", "Fen", "Gal", "Hol", "Jor", "Kav", "Lem", "Mor", "Nev", "Ors", "Pol", "Quin", "Rav", "Sel", "Tor", "Ulm", "Vek", "Wil", "Zan", "Bran", "Cas", "Dem", "Ero"];
const NAME_B = ["a", "o", "en", "ar", "in", "ov", "et", "is"];
const NAME_C = ["ski", "ner", "do", "ras", "ton", "vik", "lan", "sen", "mar", "ko", "vet", "dal"];

const NATIONALITIES = [
  "England", "Spain", "Germany", "Italy", "France", "Brazil", "Argentina", "Portugal", "Netherlands",
  "Belgium", "Croatia", "Denmark", "Nigeria", "Senegal", "Morocco", "Japan", "USA", "Uruguay", "Norway", "Poland",
];

interface Slot {
  pos: string;
  group: PositionGroup;
  n: number;
}
const SLOTS: Slot[] = [
  { pos: "Goalkeeper", group: "GK", n: 2 },
  { pos: "Centre-Back", group: "DEF", n: 4 },
  { pos: "Left-Back", group: "DEF", n: 2 },
  { pos: "Right-Back", group: "DEF", n: 2 },
  { pos: "Defensive Midfield", group: "MID", n: 2 },
  { pos: "Central Midfield", group: "MID", n: 3 },
  { pos: "Attacking Midfield", group: "MID", n: 2 },
  { pos: "Left Winger", group: "FWD", n: 2 },
  { pos: "Right Winger", group: "FWD", n: 2 },
  { pos: "Centre-Forward", group: "FWD", n: 3 },
];

// Per-90 base rates by position: goals, assists, key passes, pass %, tackles, interceptions
const BASE: Record<string, [number, number, number, number, number, number]> = {
  "Goalkeeper": [0, 0.005, 0, 66, 0, 0],
  "Centre-Back": [0.05, 0.03, 0.3, 87, 1.5, 1.6],
  "Left-Back": [0.03, 0.09, 1.0, 81, 2.0, 1.3],
  "Right-Back": [0.03, 0.09, 1.0, 81, 2.0, 1.3],
  "Defensive Midfield": [0.04, 0.06, 0.8, 88, 2.6, 1.5],
  "Central Midfield": [0.08, 0.11, 1.4, 86, 2.0, 1.2],
  "Attacking Midfield": [0.17, 0.2, 2.2, 82, 1.1, 0.7],
  "Left Winger": [0.2, 0.17, 1.9, 78, 0.9, 0.5],
  "Right Winger": [0.2, 0.17, 1.9, 78, 0.9, 0.5],
  "Centre-Forward": [0.3, 0.09, 1.1, 74, 0.5, 0.3],
};

// ---------- valuation model for the synthetic world ----------
const POS_FACTOR: Record<PositionGroup, number> = { GK: 0.6, DEF: 0.8, MID: 1.0, FWD: 1.2 };

function ageFactor(age: number): number {
  if (age <= 19) return 1.25;
  if (age <= 22) return 1.25 - 0.05 * (age - 19);
  if (age <= 26) return 1.0;
  if (age <= 29) return 1.0 - 0.1 * (age - 26) - 0.0;
  if (age <= 33) return 0.7 - 0.1 * (age - 29);
  return 0.25;
}

/** Half-year change in latent ability by age (growth when young, decline when old). */
function growth(age: number): number {
  if (age < 20) return 0.2;
  if (age < 22) return 0.14;
  if (age < 24) return 0.08;
  if (age < 27) return 0.02;
  if (age < 30) return -0.02;
  if (age < 33) return -0.08;
  return -0.14;
}

function roundValue(v: number): number {
  const step = v >= 20_000_000 ? 500_000 : v >= 1_000_000 ? 100_000 : 25_000;
  return Math.max(50_000, Math.round(v / step) * step);
}

const GRID = ["2022-12-01", "2023-06-01", "2023-12-01", "2024-06-01", "2024-12-01", "2025-06-01", "2025-12-01", "2026-06-01"];
// Season -> index into the half-year ability path (index 8 = now)
const SEASON_IDX: Record<string, number> = { "2022/23": 1, "2023/24": 3, "2024/25": 5, "2025/26": 7, "2026/27": 8 };

function addDays(iso: string, days: number): string {
  const d = new Date(iso + "T00:00:00Z");
  d.setUTCDate(d.getUTCDate() + days);
  return d.toISOString().slice(0, 10);
}

let cache: DemoDataset | null = null;

export function buildDemoDataset(): DemoDataset {
  if (cache) return cache;
  const r = mulberry32(20261201);

  const clubs: DemoClub[] = CLUB_NAMES.map((name, i) => {
    const league = LEAGUES[Math.floor(i / 6)];
    return { id: i + 1, name, leagueId: league.id, strength: clamp(league.strength + 0.25 * normal(r), 0, 1.2) };
  });

  const records: PlayerRecord[] = [];
  let nextId = 1;
  const asOf = new Date(AS_OF + "T00:00:00Z");

  for (const club of clubs) {
    const league = LEAGUES.find((l) => l.id === club.leagueId)!;
    for (const slot of SLOTS) {
      for (let k = 0; k < slot.n; k++) {
        const id = nextId++;
        const ageNow = clamp(Math.round(26 + 4.6 * normal(r)), 17, 37);
        const dob = addDays(AS_OF, -Math.round(ageNow * 365.25 + r() * 364));
        const abilityNow = normal(r) * 0.95;
        const isBackupGk = slot.group === "GK" && k === 1;
        const name = `${pick(r, FIRST_NAMES)} ${pick(r, NAME_A)}${pick(r, NAME_B)}${pick(r, NAME_C)}`;
        const noAdvanced = r() < 0.14; // source without event data -> xG etc. missing, never zero
        const nationality = pick(r, NATIONALITIES);

        // latent ability path, index 0..8 (half-year steps, 8 = now)
        const ability = new Array<number>(9).fill(0);
        ability[8] = abilityNow;
        for (let i = 7; i >= 0; i--) {
          const ageAtI = ageNow - (8 - i) * 0.5;
          ability[i] = ability[i + 1] - growth(ageAtI) - 0.07 * normal(r);
        }

        // valuations
        const valuations: Valuation[] = [];
        const lastDate = addDays("2026-10-01", Math.floor(r() * 75));
        for (let i = 0; i <= 8; i++) {
          const ageAtI = ageNow - (8 - i) * 0.5;
          if (ageAtI < 16.5) continue;
          const raw =
            Math.exp(14.45 + 1.2 * (ability[i] + club.strength)) *
            ageFactor(Math.round(ageAtI)) *
            POS_FACTOR[slot.group] *
            Math.exp(0.08 * normal(r));
          valuations.push({ date: i === 8 ? lastDate : GRID[i], value: roundValue(raw) });
        }

        // season statistics
        const stats: SeasonStat[] = [];
        for (const season of SEASONS) {
          const idx = SEASON_IDX[season];
          const ageAtSeason = ageNow - (8 - idx) * 0.5;
          if (ageAtSeason < 16.5) continue;
          const z = ability[idx] + 0.3 * club.strength;
          const partial = season === "2026/27" ? 0.42 : 1;
          const availability = isBackupGk
            ? 0.08
            : clamp(0.62 + 0.1 * z + 0.18 * normal(r) - (ageAtSeason < 19 ? 0.2 : 0), 0.08, 1);
          const minutes = Math.round(3300 * availability * partial);
          if (minutes < 90) continue;
          const appearances = Math.max(1, Math.round(minutes / clamp(70 + 8 * normal(r), 45, 90)));
          const [g0, a0, k0, p0, t0, i0] = BASE[slot.pos];
          const m90 = minutes / 90;
          const gRate = g0 * Math.exp(0.3 * z);
          const aRate = a0 * Math.exp(0.25 * z);
          const xg = gRate * m90 * Math.exp(0.08 * normal(r));
          const xa = aRate * m90 * Math.exp(0.1 * normal(r));
          const goals = poisson(r, xg * Math.exp(0.15 * normal(r)));
          const assists = poisson(r, xa * Math.exp(0.15 * normal(r)));
          const isGk = slot.group === "GK";
          const adv = !noAdvanced && !isGk;
          stats.push({
            season,
            club: club.name,
            appearances,
            minutes,
            goals,
            assists,
            xg: adv ? Math.round(xg * 10) / 10 : null,
            xa: adv ? Math.round(xa * 10) / 10 : null,
            keyPasses: adv ? Math.round(k0 * Math.exp(0.25 * z) * m90 * Math.exp(0.1 * normal(r))) : null,
            passPct: noAdvanced ? null : Math.round(clamp(p0 + 3 * z + 1.5 * normal(r), 50, 96) * 10) / 10,
            tackles: adv ? Math.round(t0 * Math.exp(0.1 * z) * m90 * Math.exp(0.1 * normal(r))) : null,
            interceptions: adv ? Math.round(i0 * Math.exp(0.1 * z) * m90 * Math.exp(0.1 * normal(r))) : null,
          });
        }

        const current = valuations[valuations.length - 1];
        // 12-month change: closest earlier valuation within +-100 days of one year before
        const target = new Date(current.date + "T00:00:00Z").getTime() - 365 * 86400000;
        let prior: Valuation | null = null;
        let best = Infinity;
        for (const v of valuations.slice(0, -1)) {
          const diff = Math.abs(new Date(v.date + "T00:00:00Z").getTime() - target);
          if (diff < best && diff <= 100 * 86400000) {
            best = diff;
            prior = v;
          }
        }

        const contractYear = 2027 + Math.floor(r() * 5);
        const player: Player = {
          id,
          name,
          age: Math.floor((asOf.getTime() - new Date(dob + "T00:00:00Z").getTime()) / (365.25 * 86400000)),
          nationality,
          position: slot.pos,
          positionGroup: slot.group,
          clubId: club.id,
          club: club.name,
          leagueId: league.id,
          league: league.name,
          foot: r() < 0.7 ? "Right" : r() < 0.85 ? "Left" : "Both",
          heightCm: Math.round(clamp((slot.group === "GK" ? 190 : slot.pos === "Centre-Back" ? 186 : 177) + 5 * normal(r), 165, 203)),
          contractExpires: r() < 0.97 ? `${contractYear}-06-30` : null,
          currentValue: current.value,
          valuationDate: current.date,
          valueChange12m: prior ? current.value / prior.value - 1 : null,
          dataLabel: "DEMO",
        };
        records.push({ player, stats, valuations });
      }
    }
  }

  cache = { leagues: LEAGUES, clubs, records };
  return cache;
}
