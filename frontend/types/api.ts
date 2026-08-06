// Mirrors backend/app/schemas/{project,usage}.py — keep in sync manually
// until the backend publishes an OpenAPI-generated client.

export interface Project {
  id: string;
  name: string;
  monthly_budget_usd: number;
  currency: string;
  created_at: string;
}

export interface DailyCost {
  date: string;
  cost: number;
}

export interface ModelCost {
  model: string;
  cost: number;
  tokens: number;
}

export interface ProviderCost {
  provider: string;
  cost: number;
  percentage: number;
}

export interface UsageSummary {
  project_id: string;
  total_cost_usd: number;
  total_tokens: number;
  daily_costs: DailyCost[];
  by_model: ModelCost[];
  by_provider: ProviderCost[];
}

export interface UsageLog {
  id: string;
  timestamp: string;
  model: string;
  provider: string;
  tokens_input: number;
  tokens_output: number;
  cost_usd: number;
  status: "success" | "error";
  latency_ms: number | null;
}

export interface PaginatedLogs {
  logs: UsageLog[];
  total: number;
  page: number;
  per_page: number;
}
