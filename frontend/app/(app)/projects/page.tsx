"use client";

import Link from "next/link";
import { useQueries } from "@tanstack/react-query";
import { apiFetch } from "@/lib/api";
import { cn } from "@/lib/utils";
import { useProjects } from "@/hooks/use-projects";
import type { Project, UsageSummary } from "@/types/api";

function formatUsd(value: number) {
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" }).format(value);
}

export default function ProjectsPage() {
  const { data: projects, isLoading, isError } = useProjects();

  // Same queryKey shape as useProjectUsage's default (no date range) call,
  // so this page shares its cache with the per-project Overview instead of
  // double-fetching.
  const usageQueries = useQueries({
    queries: (projects ?? []).map((project) => ({
      queryKey: ["usage", project.id, undefined, undefined],
      queryFn: () => apiFetch<UsageSummary>(`projects/${project.id}/usage`),
    })),
  });

  if (isLoading) {
    return (
      <div className="space-y-3">
        {Array.from({ length: 3 }).map((_, i) => (
          <div key={i} className="h-20 animate-pulse rounded-lg bg-muted" />
        ))}
      </div>
    );
  }

  if (isError) {
    return <p className="text-sm text-destructive">Failed to load your projects.</p>;
  }

  if (!projects || projects.length === 0) {
    return (
      <div className="rounded-lg border border-dashed border-border p-8 text-center">
        <p className="mb-3 text-sm text-muted-foreground">You don&apos;t have a project yet.</p>
        <Link href="/settings" className="text-sm font-medium underline">
          Create your first project
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-semibold">Projects</h1>
      <p className="text-sm text-muted-foreground">Budget used this month, per project.</p>

      <div className="space-y-3">
        {projects.map((project, i) => (
          <ProjectBudgetRow
            key={project.id}
            project={project}
            usage={usageQueries[i] ?? { isLoading: true, isError: false }}
          />
        ))}
      </div>
    </div>
  );
}

function ProjectBudgetRow({
  project,
  usage,
}: {
  project: Project;
  usage: { data?: UsageSummary; isLoading: boolean; isError: boolean };
}) {
  // month-to-date, matching the calendar-month budget it's divided by.
  const spent = usage.data?.month_to_date_cost_usd ?? 0;
  const percentUsed =
    project.monthly_budget_usd > 0 ? (spent / project.monthly_budget_usd) * 100 : 0;
  const isOverBudget = percentUsed >= 100;
  const isNearBudget = percentUsed >= 80 && percentUsed < 100;

  return (
    <div className="rounded-lg border border-border p-4">
      <div className="flex items-center justify-between gap-4">
        <div>
          <p className="font-medium">{project.name}</p>
          <p className="text-xs text-muted-foreground">
            {usage.isLoading
              ? "Loading…"
              : usage.isError
                ? "Failed to load usage"
                : `${formatUsd(spent)} of ${formatUsd(project.monthly_budget_usd)}`}
          </p>
        </div>
        {!usage.isLoading && !usage.isError && (
          <span
            className={cn(
              "shrink-0 text-sm font-semibold tabular-nums",
              isOverBudget
                ? "text-destructive"
                : isNearBudget
                  ? "text-amber-500"
                  : "text-foreground"
            )}
          >
            {percentUsed.toFixed(1)}%
          </span>
        )}
      </div>
      <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-muted">
        <div
          className={cn(
            "h-full rounded-full transition-[width]",
            isOverBudget ? "bg-destructive" : isNearBudget ? "bg-amber-500" : "bg-primary"
          )}
          style={{ width: `${Math.min(percentUsed, 100)}%` }}
        />
      </div>
    </div>
  );
}
