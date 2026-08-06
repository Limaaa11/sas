"use client";

import { DonutChart } from "@tremor/react";
import { EmptyChart } from "@/components/charts/CostTrend";
import type { ProviderCost } from "@/types/api";

export function CostByProvider({ data }: { data: ProviderCost[] }) {
  if (data.length === 0) {
    return <EmptyChart label="No provider usage yet." />;
  }

  return (
    <DonutChart
      className="h-72"
      data={data}
      category="cost"
      index="provider"
      valueFormatter={(value) => `$${value.toFixed(2)}`}
      colors={["blue", "violet", "emerald", "amber"]}
    />
  );
}
