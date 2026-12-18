import type { FootballApi } from "@/types";
import { demoApi } from "./demo/adapter";
import { liveApi } from "./live";

/** True while the app serves the synthetic DEMO dataset instead of a real backend. */
export const IS_DEMO = (import.meta.env.VITE_API_MODE ?? "demo") !== "live";

export const api: FootballApi = IS_DEMO ? demoApi : liveApi;
