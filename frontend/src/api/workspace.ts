/** Watchlists (live backend only; they need an account). */
import type { Player } from "@/types";
import { authed } from "./session";

export interface WatchlistSummary { id: number; name: string; itemCount: number; createdAt: string }
export interface WatchlistItem { player: Player; note: string | null; addedAt: string }
export interface WatchlistDetail { id: number; name: string; createdAt: string; items: WatchlistItem[] }

const j = (r: Response) => r.json();

export const workspace = {
  list: (): Promise<WatchlistSummary[]> => authed("/watchlists").then(j),
  create: (name: string): Promise<WatchlistSummary> => authed("/watchlists", { method: "POST", body: JSON.stringify({ name }) }).then(j),
  get: (id: number): Promise<WatchlistDetail> => authed(`/watchlists/${id}`).then(j),
  remove: (id: number) => authed(`/watchlists/${id}`, { method: "DELETE" }),
  add: (id: number, playerId: number, note?: string) => authed(`/watchlists/${id}/items/${playerId}`, { method: "PUT", body: JSON.stringify(note ? { note } : {}) }),
  removeItem: (id: number, playerId: number) => authed(`/watchlists/${id}/items/${playerId}`, { method: "DELETE" }),
};
