/**
 * Thin fetch wrapper around the POST-WRKT API.
 *
 * Responsibilities:
 *  - Prefix requests with the configured API base URL (app.json → extra.apiBaseUrl).
 *  - Attach the Bearer access token.
 *  - Transparently refresh the access token once on a 401 using the stored
 *    refresh token, then retry the original request.
 *  - Surface a typed ApiError with the server's detail message.
 *
 * Token persistence lives in ../lib/storage; the AuthContext owns login/logout
 * and calls setTokens/clearTokens here.
 */
import Constants from 'expo-constants';

import { TOKEN_KEYS, deleteItem, getItem, setItem } from '../lib/storage';
import type { TokenPair } from './types';

// Resolution order: EXPO_PUBLIC_API_BASE_URL (inlined at build time, used by the
// deployed web build) → app.json extra.apiBaseUrl → local dev default.
const BASE_URL: string =
  process.env.EXPO_PUBLIC_API_BASE_URL ||
  (Constants.expoConfig?.extra?.apiBaseUrl as string) ||
  'http://localhost:8000';

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

let accessToken: string | null = null;
let refreshToken: string | null = null;

export async function loadTokens(): Promise<boolean> {
  accessToken = await getItem(TOKEN_KEYS.access);
  refreshToken = await getItem(TOKEN_KEYS.refresh);
  return Boolean(accessToken);
}

export async function setTokens(pair: TokenPair): Promise<void> {
  accessToken = pair.access_token;
  refreshToken = pair.refresh_token;
  await setItem(TOKEN_KEYS.access, pair.access_token);
  await setItem(TOKEN_KEYS.refresh, pair.refresh_token);
}

export async function clearTokens(): Promise<void> {
  accessToken = null;
  refreshToken = null;
  await deleteItem(TOKEN_KEYS.access);
  await deleteItem(TOKEN_KEYS.refresh);
}

async function tryRefresh(): Promise<boolean> {
  if (!refreshToken) return false;
  const res = await fetch(`${BASE_URL}/auth/refresh`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh_token: refreshToken }),
  });
  if (!res.ok) return false;
  await setTokens((await res.json()) as TokenPair);
  return true;
}

type RequestOptions = {
  method?: string;
  body?: unknown;
  /** Append these as query-string params (used by the OAuth2-style login). */
  query?: Record<string, string | number | boolean | undefined>;
  auth?: boolean; // default true
};

function buildUrl(path: string, query?: RequestOptions['query']): string {
  const url = new URL(`${BASE_URL}${path}`);
  if (query) {
    for (const [k, v] of Object.entries(query)) {
      if (v !== undefined) url.searchParams.set(k, String(v));
    }
  }
  return url.toString();
}

async function raw(path: string, opts: RequestOptions, retry = true): Promise<Response> {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' };
  if (opts.auth !== false && accessToken) headers.Authorization = `Bearer ${accessToken}`;

  const res = await fetch(buildUrl(path, opts.query), {
    method: opts.method ?? 'GET',
    headers,
    body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
  });

  // Refresh-and-retry once on an expired access token.
  if (res.status === 401 && retry && opts.auth !== false && (await tryRefresh())) {
    return raw(path, opts, false);
  }
  return res;
}

export async function apiRequest<T>(path: string, opts: RequestOptions = {}): Promise<T> {
  const res = await raw(path, opts);
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const data = await res.json();
      detail = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail);
    } catch {
      // non-JSON error body; keep statusText
    }
    throw new ApiError(res.status, detail);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export const api = {
  get: <T>(path: string, query?: RequestOptions['query']) =>
    apiRequest<T>(path, { query }),
  post: <T>(path: string, body?: unknown, query?: RequestOptions['query']) =>
    apiRequest<T>(path, { method: 'POST', body, query }),
  patch: <T>(path: string, body?: unknown) =>
    apiRequest<T>(path, { method: 'PATCH', body }),
  del: <T>(path: string, query?: RequestOptions['query']) =>
    apiRequest<T>(path, { method: 'DELETE', query }),
};
