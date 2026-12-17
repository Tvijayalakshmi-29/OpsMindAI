import type {
  AnalyticsOverview,
  ChatMessage,
  DemoScenario,
  HealthStatus,
  Incident,
  MemoryComparisonResponse,
  MemoryListResponse,
  RecalledMemoryItem,
} from '../types';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '';

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 60000);
  try {
    const res = await fetch(`${API_BASE}${path}`, {
      ...options,
      signal: controller.signal,
    });
    if (!res.ok) {
      let detail = `Request failed with status ${res.status}`;
      try {
        const body = await res.json();
        detail = body.detail || body.message || detail;
      } catch {
        // Ignore JSON parse failure on error body
      }
      throw new ApiError(detail, res.status);
    }
    return (await res.json()) as T;
  } catch (err) {
    if (err instanceof ApiError) throw err;
    if ((err as Error).name === 'AbortError') {
      throw new ApiError('Request timed out after 60 seconds.', 408);
    }
    throw new ApiError((err as Error).message || 'Network error while contacting backend.', 0);
  } finally {
    clearTimeout(timeout);
  }
}

export const api = {
  getHealth: () => request<HealthStatus>('/api/health'),

  getAnalytics: () => request<AnalyticsOverview>('/api/analytics/overview'),

  listIncidents: (params?: {
    search?: string;
    severity?: string;
    status?: string;
    worked?: string;
  }) => {
    const query = new URLSearchParams();
    if (params?.search) query.set('search', params.search);
    if (params?.severity) query.set('severity', params.severity);
    if (params?.status) query.set('status', params.status);
    if (params?.worked) query.set('worked', params.worked);
    const qs = query.toString();
    return request<Incident[]>(`/api/incidents${qs ? `?${qs}` : ''}`);
  },

  getIncident: (id: string) => request<Incident>(`/api/incidents/${encodeURIComponent(id)}`),

  analyzeIncident: (payload: {
    logs: string;
    service_name: string;
    deployment_version: string;
    title?: string;
    is_synthetic_demo?: boolean;
  }) =>
    request<Incident>('/api/incidents/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  uploadIncidentLog: (formData: FormData) =>
    request<Incident>('/api/incidents/upload', {
      method: 'POST',
      body: formData,
    }),

  submitFeedback: (
    incidentId: string,
    payload: {
      solution_worked: boolean;
      actual_resolution: string;
      engineer_feedback: string;
      resolution_time_minutes?: number;
    }
  ) =>
    request<Incident>(`/api/incidents/${encodeURIComponent(incidentId)}/feedback`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  compareMemory: (payload: {
    logs: string;
    service_name: string;
    deployment_version: string;
  }) =>
    request<MemoryComparisonResponse>('/api/incidents/compare-memory', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    }),

  getMemories: (searchQuery?: string) => {
    const qs = searchQuery ? `?search_query=${encodeURIComponent(searchQuery)}` : '';
    return request<MemoryListResponse>(`/api/memory${qs}`);
  },

  recallMemory: (query: string, budget: 'low' | 'mid' | 'high' = 'mid') =>
    request<{
      connected: boolean;
      results: RecalledMemoryItem[];
      error?: string | null;
    }>('/api/memory/recall', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query, budget }),
    }),

  reflectMemory: (query: string, context?: string) =>
    request<{
      connected: boolean;
      answer: string;
      error?: string | null;
    }>('/api/memory/reflect', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query, context }),
    }),

  getChatHistory: (sessionId = 'default') =>
    request<ChatMessage[]>(`/api/chat/history?session_id=${encodeURIComponent(sessionId)}`),

  sendChat: (message: string, sessionId = 'default') =>
    request<{
      session_id: string;
      reply: string;
      recalled_memories: RecalledMemoryItem[];
      reflection_summary?: string | null;
      hindsight_used: boolean;
      hindsight_error?: string | null;
      model_used: string;
      created_at: string;
    }>('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message, session_id: sessionId }),
    }),

  getDemoScenarios: () => request<DemoScenario[]>('/api/demo/scenarios'),

  runDemoScenario: (key: string) =>
    request<Incident>(`/api/demo/run/${encodeURIComponent(key)}`, {
      method: 'POST',
    }),

  resetDemoData: () =>
    request<{ deleted_count: number; message: string }>('/api/demo/reset', {
      method: 'DELETE',
    }),
};
