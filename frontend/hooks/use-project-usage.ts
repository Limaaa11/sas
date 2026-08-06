"use client";

import { useQuery } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api";
import type { UsageSummary } from "@/types/api";

interface DateRange {
  from?: string;
  to?: string;
}

export function useProjectUsage(projectId: string | undefined, range: DateRange = {}) {
  const params = new URLSearchParams();
  if (range.from) params.set("from", range.from);
  if (range.to) params.set("to", range.to);
  const qs = params.toString();

  return useQuery({
    queryKey: ["usage", projectId, range.from, range.to],
    queryFn: () => apiFetch<UsageSummary>(`projects/${projectId}/usage${qs ? `?${qs}` : ""}`),
    enabled: Boolean(projectId),
  });
}
