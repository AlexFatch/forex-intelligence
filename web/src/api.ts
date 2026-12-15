export type Page<T> = { count: number; next: string | null; previous: string | null; results: T[] };

export type InstrumentCategory = {
  id: number;
  slug: string;
  name: string;
  requires_currency_pair: boolean;
};

export type Instrument = {
  id: number;
  symbol: string;
  display_name: string;
  category: string;
  base_currency: string;
  quote_currency: string;
  pip_size: string;
  price_precision: number;
  is_active: boolean;
};

export type SignalTarget = { position: number; price: string };
export type SignalRevision = {
  id: number;
  revision_number: number;
  instrument: number;
  instrument_symbol: string;
  instrument_precision: number;
  direction: 'buy' | 'sell';
  signal_type: 'market' | 'pending';
  entry_price: string;
  entry_range_min: string | null;
  entry_range_max: string | null;
  stop_loss: string;
  take_profit_targets: SignalTarget[];
  expires_at: string;
  created_at: string;
};

export type Signal = {
  id: number;
  origin: 'human' | 'ai' | 'hybrid';
  status: 'draft' | 'candidate' | 'pending_review' | 'approved' | 'published' | 'rejected' | 'cancelled' | 'expired';
  current_revision: SignalRevision | null;
  created_at: string;
  updated_at: string;
};

export type SignalEvent = {
  id: number;
  revision: number;
  event_type: string;
  from_status: string;
  to_status: string;
  actor: number | null;
  reason: string;
  metadata: Record<string, unknown>;
  created_at: string;
};

export type SignalReview = {
  id: number;
  revision: number;
  reviewer: number | null;
  decision: 'approved' | 'rejected';
  reason: string;
  created_at: string;
};

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? '';

function errorMessage(payload: unknown, fallback: string): string {
  if (typeof payload === 'string' && payload) return payload;
  if (payload && typeof payload === 'object') {
    const entries = Object.entries(payload as Record<string, unknown>);
    const messages = entries.flatMap(([key, value]) => {
      const parts = Array.isArray(value) ? value : [value];
      return parts.map((part) => `${key}: ${typeof part === 'string' ? part : JSON.stringify(part)}`);
    });
    if (messages.length) return messages.join(' · ');
  }
  return fallback;
}

export async function apiRequest<T>(path: string, token: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      Accept: 'application/json',
      ...(init.body ? { 'Content-Type': 'application/json' } : {}),
      Authorization: `Bearer ${token}`,
      ...init.headers,
    },
  });
  if (response.ok) return response.json() as Promise<T>;

  const payload = await response.json().catch(() => null) as unknown;
  if (response.status === 401) throw new Error('Your session has expired. Sign in again.');
  if (response.status === 403) throw new Error('Your account does not have permission to do that. Ask an administrator to review your role permissions.');
  throw new Error(errorMessage(payload, `The API returned ${response.status}.`));
}

export function apiLogin(username: string, password: string): Promise<{ access: string; refresh: string }> {
  return fetch(`${API_BASE}/api/v1/auth/token/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify({ username, password }),
  }).then(async (response) => {
    const payload = await response.json().catch(() => null) as unknown;
    if (!response.ok) throw new Error(response.status === 401 ? 'Those sign-in details were not accepted.' : errorMessage(payload, `The API returned ${response.status}.`));
    return payload as { access: string; refresh: string };
  });
}

export function post<T>(path: string, token: string, body: unknown = {}): Promise<T> {
  return apiRequest<T>(path, token, { method: 'POST', body: JSON.stringify(body) });
}

export function patch<T>(path: string, token: string, body: unknown): Promise<T> {
  return apiRequest<T>(path, token, { method: 'PATCH', body: JSON.stringify(body) });
}
