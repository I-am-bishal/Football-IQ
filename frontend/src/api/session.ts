/**
 * Auth session for the live backend. The access token (15 min) lives only in memory; the refresh token (7 days, rotated on every
 * use) is kept in localStorage so a reload keeps you signed in. Trade-off: anything that can run script on this origin could read it,
 * so the app renders no untrusted HTML. Demo mode has no accounts.
 */
import { useSyncExternalStore } from "react";
import { ApiError } from "./errors";

const BASE = (import.meta.env.VITE_API_URL as string | undefined) ?? "http://localhost:8000";
const KEY = "footballiq.refresh";

export interface User {
  id: number;
  email: string;
  displayName: string;
  role: "admin" | "analyst" | "user";
}
interface Tokens {
  accessToken: string;
  refreshToken: string;
  expiresIn: number;
  user: User;
}

let access: string | null = null;
let user: User | null = null;
let booted = false;
const listeners = new Set<() => void>();
const emit = () => listeners.forEach((l) => l());

function store(r: string | null) {
  try {
    if (r) localStorage.setItem(KEY, r);
    else localStorage.removeItem(KEY);
  } catch {
    /* storage unavailable: the session just lasts until reload */
  }
}
function saved(): string | null {
  try {
    return localStorage.getItem(KEY);
  } catch {
    return null;
  }
}
function adopt(t: Tokens) {
  access = t.accessToken;
  user = t.user;
  store(t.refreshToken);
  emit();
}
function clear() {
  access = null;
  user = null;
  store(null);
  emit();
}

async function raw(path: string, init: RequestInit = {}): Promise<Response> {
  try {
    return await fetch(`${BASE}${path}`, init);
  } catch {
    throw new ApiError("Cannot reach the Football IQ API. Is the backend running?", 0);
  }
}
async function fail(res: Response): Promise<never> {
  let detail: unknown = res.statusText;
  try {
    const b = await res.json();
    detail = b?.detail ?? detail;
  } catch {
    /* non-JSON body */
  }
  // FastAPI validation errors are a list of {msg}
  if (Array.isArray(detail)) detail = detail.map((d) => String((d as { msg?: string }).msg ?? "").replace(/^Value error, /, "")).join("; ");
  throw new ApiError(typeof detail === "string" && detail ? detail : "Request failed.", res.status);
}

const json = (body: unknown): RequestInit => ({ method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json" }, body: JSON.stringify(body) });

export async function login(email: string, password: string): Promise<void> {
  const res = await raw("/auth/login", json({ email, password }));
  if (!res.ok) await fail(res);
  adopt(await res.json());
}
export async function register(email: string, password: string, displayName: string): Promise<void> {
  const res = await raw("/auth/register", json({ email, password, displayName }));
  if (!res.ok) await fail(res);
  adopt(await res.json());
}
/** Called after sign-out so per-user cached data is dropped. */
export const onSignOut = new Set<() => void>();

export async function logout(): Promise<void> {
  const r = saved();
  clear();
  onSignOut.forEach((f) => f());
  if (r) await raw("/auth/logout", json({ refreshToken: r })).catch(() => undefined);
}

let refreshing: Promise<boolean> | null = null;
/** Exchange the stored refresh token for a new pair. Concurrent callers share one request (tokens rotate, so a second use would fail). */
function refresh(): Promise<boolean> {
  refreshing ??= (async () => {
    const r = saved();
    if (!r) return false;
    try {
      const res = await raw("/auth/refresh", json({ refreshToken: r }));
      if (!res.ok) {
        if (res.status === 401 || res.status === 403 || res.status === 422) clear();
        return false;
      }
      adopt(await res.json());
      return true;
    } catch {
      return false;
    } finally {
      refreshing = null;
    }
  })();
  return refreshing;
}

/** Restore a session after a page reload (no-op if there is none). */
export async function boot(): Promise<void> {
  if (booted) return;
  booted = true;
  if (saved()) await refresh();
  emit();
}

/** Authenticated request; retries once after refreshing an expired access token. */
export async function authed(path: string, init: RequestInit = {}): Promise<Response> {
  const run = () => raw(path, { ...init, headers: { Accept: "application/json", ...(init.body ? { "Content-Type": "application/json" } : {}), ...(access ? { Authorization: `Bearer ${access}` } : {}), ...init.headers } });
  let res = await run();
  if (res.status === 401 && (await refresh())) res = await run();
  if (!res.ok) await fail(res);
  return res;
}

function subscribe(l: () => void) {
  listeners.add(l);
  return () => void listeners.delete(l);
}
export function useUser(): User | null {
  return useSyncExternalStore(subscribe, () => user);
}
