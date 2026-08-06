"use client";

import { BarChart } from "@tremor/react";
import { EmptyChart } from "@/components/charts/CostTrend";
import type { ModelCost } from "@/types/api";

export function CostByModel({ data }: { data: ModelCost[] }) {
  if (data.length === 0) {
    return <EmptyChart label="No model usage yet." />;
  }

  return (
    <BarChart
      className="h-72"
      data={data}
      index="model"
      categories={["cost"]}
      colors={["violet"]}
      valueFormatter={(value) => `$${value.toFixed(2)}`}
      showLegend={false}
    />
  );
}
