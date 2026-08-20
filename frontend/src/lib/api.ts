/**
 * Thin client for the FastAPI backend. Stores the JWT in memory + localStorage
 * (client components only) and attaches it to authenticated requests.
 */
const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export type Item = {
  id: string;
  title: string;
  description: string;
  category: string;
  tags: string[];
  popularity: number;
  created_at: string;
};

export type Recommendation = {
  item: Item;
  score: number;
  reason: string;
};

export type RecommendationResponse = {
  user_id: string;
  algorithm_variant: string;
  generated_from_cache: boolean;
  recommendations: Recommendation[];
};

function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("access_token");
}

export function setToken(token: string) {
  localStorage.setItem("access_token", token);
}

export function clearToken() {
  localStorage.removeItem("access_token");
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const res = await fetch(`${API_URL}${path}`, { ...options, headers });
  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(body.detail || `Request failed: ${res.status}`);
  }
  return res.json();
}

export const api = {
  register: (email: string, password: string, full_name?: string) =>
    request("/api/v1/auth/register", { method: "POST", body: JSON.stringify({ email, password, full_name }) }),

  login: (email: string, password: string) =>
    request<{ access_token: string }>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),

  me: () => request("/api/v1/users/me"),

  listItems: (params: { category?: string; search?: string; limit?: number } = {}) => {
    const qs = new URLSearchParams(params as Record<string, string>).toString();
    return request<Item[]>(`/api/v1/items${qs ? `?${qs}` : ""}`);
  },

  getRecommendations: (limit = 10, category?: string) => {
    const qs = new URLSearchParams({ limit: String(limit), ...(category ? { category } : {}) }).toString();
    return request<RecommendationResponse>(`/api/v1/recommendations?${qs}`);
  },

  sendEvent: (item_id: string, event_type: "view" | "click" | "like" | "save" | "purchase") =>
    request("/api/v1/events", { method: "POST", body: JSON.stringify({ item_id, event_type }) }),

  analyticsSummary: () => request("/api/v1/analytics/summary"),
};
