"use client";

import { useMemo, useState } from "react";
import { RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { KpiCard } from "@/components/kpi-card";
import { CostTrend } from "@/components/charts/CostTrend";
import { CostByModel } from "@/components/charts/CostByModel";
import { CostByProvider } from "@/components/charts/CostByProvider";
import { useProjectUsage } from "@/hooks/use-project-usage";
import type { DailyCost, Project } from "@/types/api";

const RANGE_OPTIONS = [
  { label: "Last 7 days", days: 7 },
  { label: "Last 30 days", days: 30 },
  { label: "Last 90 days", days: 90 },
];

function formatUsd(value: number) {
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" }).format(value);
}

/** Client-side day-over-day trend: last 7 days of the range vs the 7 days
 * before that. The backend's UsageSummary doesn't compute this server-side
 * (no trend_7days field), so it's derived here from daily_costs. */
function computeTrend(dailyCosts: DailyCost[]): { value: number; positive: boolean } | undefined {
  if (dailyCosts.length < 14) return undefined;
  const sorted = [...dailyCosts].sort((a, b) => a.date.localeCompare(b.date));
  const last7 = sorted.slice(-7).reduce((sum, d) => sum + d.cost, 0);
  const prev7 = sorted.slice(-14, -7).reduce((sum, d) => sum + d.cost, 0);
  if (prev7 === 0) return undefined;
  const changePercent = ((last7 - prev7) / prev7) * 100;
  // "positive" drives color only: lower spend is good news, shown in green.
  return { value: changePercent, positive: changePercent <= 0 };
}

export function Overview({ project }: { project: Project }) {
  const [rangeDays, setRangeDays] = useState(30);
  const from = useMemo(
    () => new Date(Date.now() - rangeDays * 86_400_000).toISOString(),
    [rangeDays]
  );

  const {
    data: usage,
    isLoading,
    isError,
    error,
    refetch,
    isFetching,
  } = useProjectUsage(project.id, { from });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-xl font-semibold">{project.name}</h1>
        <div className="flex items-center gap-2">
          <select
            value={rangeDays}
            onChange={(e) => setRangeDays(Number(e.target.value))}
            className="rounded-md border border-border bg-background px-2 py-1.5 text-sm"
          >
            {RANGE_OPTIONS.map((opt) => (
              <option key={opt.days} value={opt.days}>
                {opt.label}
              </option>
            ))}
          </select>
          <Button variant="outline" size="sm" onClick={() => refetch()} disabled={isFetching}>
            <RefreshCw className={cnSpin(isFetching)} />
            Refresh
          </Button>
        </div>
      </div>

      {isLoading && <OverviewSkeleton />}

      {isError && !isLoading && (
        <div className="rounded-md border border-destructive/50 bg-destructive/10 p-4 text-sm text-destructive">
          Failed to load usage data: {error instanceof Error ? error.message : "Unknown error"}
          <Button variant="outline" size="sm" className="ml-3" onClick={() => refetch()}>
            Retry
          </Button>
        </div>
      )}

      {usage && !isLoading && (
        <>
          <KpiGrid project={project} usage={usage} />

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <ChartCard title="Daily cost">
              <CostTrend data={usage.daily_costs} />
            </ChartCard>
            <ChartCard title="Cost by provider">
              <CostByProvider data={usage.by_provider} />
            </ChartCard>
          </div>

          <ChartCard title="Cost by model">
            <CostByModel data={usage.by_model} />
          </ChartCard>
        </>
      )}
    </div>
  );
}

function KpiGrid({
  project,
  usage,
}: {
  project: Project;
  usage: NonNullable<ReturnType<typeof useProjectUsage>["data"]>;
}) {
  // Deliberately month-to-date, not usage.total_cost_usd: the latter covers
  // the selected range, so dividing a 90-day total by a monthly budget
  // reported percentages roughly 3x too high.
  const percentUsed =
    project.monthly_budget_usd > 0
      ? (usage.month_to_date_cost_usd / project.monthly_budget_usd) * 100
      : 0;
  const trend = computeTrend(usage.daily_costs);

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <KpiCard label="Total spent" value={formatUsd(usage.total_cost_usd)} hint="Selected range" />
      <KpiCard label="Monthly budget" value={formatUsd(project.monthly_budget_usd)} />
      <KpiCard
        label="Budget used"
        value={`${percentUsed.toFixed(1)}%`}
        hint={
          percentUsed >= 80
            ? "Approaching budget limit"
            : `${formatUsd(usage.month_to_date_cost_usd)} this month`
        }
      />
      <KpiCard
        label="7-day trend"
        value={trend ? `${trend.value > 0 ? "+" : ""}${trend.value.toFixed(1)}%` : "—"}
        trend={trend}
      />
    </div>
  );
}

function ChartCard({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="rounded-lg border border-border p-4">
      <h2 className="mb-2 text-sm font-medium text-muted-foreground">{title}</h2>
      {children}
    </div>
  );
}

function cnSpin(spinning: boolean) {
  return `mr-2 h-3.5 w-3.5 ${spinning ? "animate-spin" : ""}`;
}

function OverviewSkeleton() {
  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <div key={i} className="h-24 animate-pulse rounded-lg bg-muted" />
        ))}
      </div>
      <div className="h-72 animate-pulse rounded-lg bg-muted" />
    </div>
  );
}
