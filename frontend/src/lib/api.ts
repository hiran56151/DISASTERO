import type {
  DisasterType,
  DisasterTypeSpec,
  HistoricalEventItem,
  LocationItem,
  RiskAssessmentResponse,
  SimulationComparisonResponse,
} from "@/types/api";

const rawApiBase =
  process.env.NEXT_PUBLIC_API_BASE_URL ||
  (process.env.NEXT_PUBLIC_API_HOST
    ? process.env.NEXT_PUBLIC_API_HOST.startsWith("http")
      ? process.env.NEXT_PUBLIC_API_HOST
      : `https://${process.env.NEXT_PUBLIC_API_HOST}`
    : "");

export const API_BASE = rawApiBase ? rawApiBase.replace(/\/$/, "") : "http://127.0.0.1:8000";

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const token = typeof window !== "undefined" ? window.localStorage.getItem("dl_auth_token") : null;
  const headers: Record<string, string> = {
    ...(init?.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...((init?.headers as Record<string, string>) || {}),
  };

  const res = await fetch(`${API_BASE}/api/v1${path}`, {
    ...init,
    headers,
  });

  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const errBody = await res.json();
      if (errBody?.detail) detail = String(errBody.detail);
    } catch {
      // ignore json parse failure
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => apiFetch<Record<string, unknown>>("/health"),
  getLocations: (params?: { state?: string; include_synthetic?: boolean }) => {
    const qs = new URLSearchParams();
    if (params?.state) qs.set("state", params.state);
    if (params?.include_synthetic !== undefined) {
      qs.set("include_synthetic", String(params.include_synthetic));
    }
    return apiFetch<LocationItem[]>(`/locations?${qs.toString()}`);
  },
  searchLocations: (q: string) =>
    apiFetch<LocationItem[]>(`/locations/search?q=${encodeURIComponent(q)}`),
  getDisasterTypes: () => apiFetch<DisasterTypeSpec[]>("/disasters/types"),

  assessRisk: (body: {
    location_id: string;
    disaster_type: DisasterType;
    analysis_period?: string | null;
    include_synthetic?: boolean;
  }) =>
    apiFetch<RiskAssessmentResponse>("/risk/assess", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  simulateRisk: (body: {
    location_id: string;
    disaster_type: DisasterType;
    overrides: Record<string, number | undefined>;
  }) =>
    apiFetch<SimulationComparisonResponse>("/risk/simulate", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  compareLocations: (body: {
    location_ids: string[];
    disaster_type: DisasterType;
    include_synthetic?: boolean;
  }) =>
    apiFetch<{ disaster_type: string; comparisons: RiskAssessmentResponse[] }>("/risk/compare", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  getHistoryEvents: (params: Record<string, string | number | boolean | undefined>) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "") qs.set(k, String(v));
    });
    return apiFetch<{ total: number; events: HistoricalEventItem[] }>(`/history/events?${qs.toString()}`);
  },

  getHistoryTrends: (params: { location_id?: string; disaster_type?: string; include_synthetic?: boolean }) => {
    const qs = new URLSearchParams();
    if (params.location_id) qs.set("location_id", params.location_id);
    if (params.disaster_type) qs.set("disaster_type", params.disaster_type);
    if (params.include_synthetic !== undefined) {
      qs.set("include_synthetic", String(params.include_synthetic));
    }
    return apiFetch<Record<string, unknown>>(`/history/trends?${qs.toString()}`);
  },

  getSimilarEvents: (location_id: string, disaster_type: string) =>
    apiFetch<{
      location_id: string;
      location_name: string;
      disaster_type: string;
      similar_events: Array<Record<string, unknown>>;
    }>(`/history/similar?location_id=${encodeURIComponent(location_id)}&disaster_type=${encodeURIComponent(disaster_type)}`),

  getObservations: (location_id: string, include_nasa_power = false) =>
    apiFetch<Record<string, unknown>>(
      `/weather/observations?location_id=${encodeURIComponent(location_id)}&include_nasa_power=${include_nasa_power}`
    ),

  getForecast: (location_id: string) =>
    apiFetch<Record<string, unknown>>(`/weather/forecast?location_id=${encodeURIComponent(location_id)}`),

  getAlerts: (state?: string) =>
    apiFetch<Record<string, unknown>>(`/alerts${state ? `?state=${encodeURIComponent(state)}` : ""}`),

  generatePreparedness: (body: {
    location_id: string;
    disaster_type: DisasterType;
    profile_type: string;
    accessibility_needs: string[];
    scenario_level: string;
    language: string;
  }) =>
    apiFetch<Record<string, unknown>>("/preparedness/generate", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  chatAssistant: (body: {
    message: string;
    location_id?: string;
    disaster_type?: DisasterType;
    language?: string;
  }) =>
    apiFetch<{
      answer: string;
      mode: string;
      emergency_escalated: boolean;
      sources: string[];
      disclaimer: string;
    }>("/assistant/chat", {
      method: "POST",
      body: JSON.stringify(body),
    }),

  getModelMetrics: () => apiFetch<Record<string, unknown>>("/models/metrics"),
  getBacktesting: (params?: { hazard_type?: string; only_real?: boolean }) => {
    const qs = new URLSearchParams();
    if (params?.hazard_type) qs.set("hazard_type", params.hazard_type);
    if (params?.only_real) qs.set("only_real", "true");
    return apiFetch<{ summary: Record<string, unknown>; cases: Array<Record<string, unknown>> }>(
      `/models/backtesting?${qs.toString()}`
    );
  },
  getModelVersions: () => apiFetch<Array<Record<string, unknown>>>("/models/versions"),
  getDataQuality: () => apiFetch<Record<string, unknown>>("/data/quality"),
  getDataSources: () => apiFetch<Record<string, unknown>>("/data/sources"),

  downloadPdfReport: async (body: {
    location_id: string;
    disaster_type: DisasterType;
    include_synthetic?: boolean;
  }) => {
    const res = await fetch(`${API_BASE}/api/v1/reports/generate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    if (!res.ok) throw new Error("Failed to generate PDF report");
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `disastero_${body.location_id}_${body.disaster_type}.pdf`.toLowerCase();
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },

  login: (email: string, password: string) =>
    apiFetch<{
      access_token: string;
      user: { user_id: string; email: string; display_name: string; role: string };
    }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  getMe: () => apiFetch<{ authenticated: boolean; role: string; email?: string }>("/auth/me"),
  getAuditLogs: () => apiFetch<Array<Record<string, unknown>>>("/admin/audit-logs"),
  getAdminUsers: () => apiFetch<Array<Record<string, unknown>>>("/admin/users"),
  retrainModels: () => apiFetch<Record<string, unknown>>("/admin/models/retrain", { method: "POST" }),
  uploadDataset: (formData: FormData) =>
    apiFetch<Record<string, unknown>>("/admin/datasets/upload", {
      method: "POST",
      body: formData,
    }),
};
