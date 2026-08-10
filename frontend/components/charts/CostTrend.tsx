"use client";

import { AreaChart } from "@tremor/react";
import type { DailyCost } from "@/types/api";

export function CostTrend({ data }: { data: DailyCost[] }) {
  if (data.length === 0) {
    return <EmptyChart label="No usage in this range yet." />;
  }

  return (
    <AreaChart
      className="h-72"
      data={data}
      index="date"
      categories={["cost"]}
      colors={["indigo"]}
      valueFormatter={(value) => `$${value.toFixed(2)}`}
      showLegend={false}
    />
  );
}

export function EmptyChart({ label }: { label: string }) {
  return (
    <div className="flex h-72 items-center justify-center text-sm text-muted-foreground">
      {label}
    </div>
  );
}
