export type SeverityLevel = 'critical' | 'high' | 'medium' | 'low';
export type ResolutionStatus = 'open' | 'investigating' | 'resolved' | 'failed';

export interface RecommendedStep {
  step: string;
  rationale: string;
  requires_human_approval: boolean;
  command_hint?: string | null;
}

export interface RecalledMemoryItem {
  memory_id?: string | null;
  text: string;
  memory_type: string;
  context?: string | null;
  occurred_at?: string | null;
  source_chunk?: string | null;
  metadata: Record<string, unknown>;
}

export interface Incident {
  id: string;
  title: string;
  service_name: string;
  deployment_version: string;
  raw_logs_sanitized: string;
  error_category: string;
  severity: SeverityLevel;
  ai_diagnosis: string;
  root_cause: string;
  confidence_score: number;
  confidence_explanation: string;
  recommended_steps: RecommendedStep[];
  similar_incidents: RecalledMemoryItem[];
  historical_facts: string[];
  new_hypotheses: string[];
  actual_resolution?: string | null;
  resolution_status: ResolutionStatus;
  solution_worked?: boolean | null;
  engineer_feedback?: string | null;
  hindsight_memory_stored: boolean;
  hindsight_document_id?: string | null;
  hindsight_error?: string | null;
  model_used: string;
  is_synthetic_demo: boolean;
  resolution_time_minutes?: number | null;
  redactions_applied: number;
  tool_trace: Array<Record<string, unknown>>;
  created_at: string;
  resolved_at?: string | null;
}

export interface MemoryComparisonSide {
  diagnosis: string;
  root_cause: string;
  severity: SeverityLevel;
  confidence_score: number;
  confidence_explanation: string;
  recommended_steps: RecommendedStep[];
  historical_facts: string[];
  new_hypotheses: string[];
  model_used: string;
}

export interface MemoryComparisonResponse {
  without_hindsight: MemoryComparisonSide;
  with_hindsight: MemoryComparisonSide;
  retrieved_memory_count: number;
  recalled_memories: RecalledMemoryItem[];
  historical_outcomes: Array<{
    incident_id?: string;
    title?: string;
    solution_worked?: boolean | null;
    actual_resolution?: string | null;
    text?: string;
  }>;
  memory_influence_explanation: string;
  hindsight_connected: boolean;
  hindsight_error?: string | null;
}

export interface ChatMessage {
  id?: number;
  session_id: string;
  role: 'user' | 'assistant';
  content: string;
  recalled_memories: RecalledMemoryItem[];
  reflection_summary?: string | null;
  hindsight_used: boolean;
  hindsight_error?: string | null;
  model_used?: string;
  created_at: string;
}

export interface DemoScenario {
  key: string;
  step_number: number;
  title: string;
  service_name: string;
  deployment_version: string;
  expected_learning_behavior: string;
  suggested_confirmed_resolution: string;
  logs: string;
  is_synthetic_demo: boolean;
}

export interface HealthStatus {
  status: 'healthy' | 'degraded';
  app_name: string;
  groq_configured: boolean;
  groq_primary_model: string;
  groq_fallback_model: string;
  hindsight_configured: boolean;
  hindsight_connected: boolean;
  hindsight_bank_id: string;
  hindsight_api_url: string;
  hindsight_error?: string | null;
  database_connected: boolean;
}

export interface AnalyticsOverview {
  total_incidents: number;
  active_incidents: number;
  resolved_incidents: number;
  failed_incidents: number;
  recurring_incidents: number;
  avg_resolution_time_minutes: number | null;
  successful_resolution_rate: number | null;
  ai_recommendations_count: number;
  hindsight_synced_count: number;
  severity_distribution: Array<{ name: string; value: number }>;
  category_distribution: Array<{ category: string; count: number; resolved: number }>;
  incident_trends: Array<{ date: string; total: number; resolved: number; recurring: number }>;
  recent_activity: Incident[];
}

export interface MemoryListResponse {
  connected: boolean;
  bank_id: string;
  items: RecalledMemoryItem[];
  total: number;
  error?: string | null;
  local_relationships: Array<{
    incident_id: string;
    title: string;
    error_category: string;
    service_name: string;
    severity: SeverityLevel;
    solution_worked: boolean | null;
    actual_resolution: string | null;
    hindsight_memory_stored: boolean;
    hindsight_document_id: string | null;
    created_at: string;
  }>;
}
