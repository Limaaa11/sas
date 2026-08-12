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
  /** Spend within the requested from/to window. */
  total_cost_usd: number;
  /** Spend since the 1st of the current month. Always use this (not
   * total_cost_usd) against monthly_budget_usd -- the budget is a
   * calendar-month figure and doesn't track the selected date range. */
  month_to_date_cost_usd: number;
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

export interface ApiKey {
  id: string;
  name: string;
  key_prefix: string;
  created_at: string;
  last_used_at: string | null;
  is_active: boolean;
}

export interface ApiKeyCreated {
  id: string;
  key: string;
  /** Signs SDK requests to /v1/ingest. Shown only once, like `key`. */
  hmac_secret: string;
  key_prefix: string;
  created_at: string;
}
