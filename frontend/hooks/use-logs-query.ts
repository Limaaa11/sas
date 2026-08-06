"use client";

import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api";
import type { PaginatedLogs } from "@/types/api";

export interface LogsFilters {
  page?: number;
  limit?: number;
  model?: string;
  status?: "success" | "error";
}

export function useLogsQuery(projectId: string | undefined, filters: LogsFilters = {}) {
  const params = new URLSearchParams();
  params.set("page", String(filters.page ?? 1));
  params.set("limit", String(filters.limit ?? 100));
  if (filters.model) params.set("model", filters.model);
  if (filters.status) params.set("status", filters.status);

  return useQuery({
    queryKey: ["usage-logs", projectId, filters.page, filters.limit, filters.model, filters.status],
    queryFn: () => apiFetch<PaginatedLogs>(`projects/${projectId}/usage/logs?${params.toString()}`),
    enabled: Boolean(projectId),
    placeholderData: keepPreviousData,
  });
}
