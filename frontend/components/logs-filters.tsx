"use client";

import { Button } from "@/components/ui/button";

interface LogsFiltersProps {
  model: string;
  status: "" | "success" | "error";
  onModelChange: (value: string) => void;
  onStatusChange: (value: "" | "success" | "error") => void;
  onReset: () => void;
}

export function LogsFilters({
  model,
  status,
  onModelChange,
  onStatusChange,
  onReset,
}: LogsFiltersProps) {
  return (
    <div className="flex flex-wrap items-center gap-2">
      <input
        placeholder="Filter by model..."
        value={model}
        onChange={(e) => onModelChange(e.target.value)}
        className="rounded-md border border-border bg-background px-3 py-1.5 text-sm"
      />
      <select
        value={status}
        onChange={(e) => onStatusChange(e.target.value as "" | "success" | "error")}
        className="rounded-md border border-border bg-background px-3 py-1.5 text-sm"
      >
        <option value="">All statuses</option>
        <option value="success">Success</option>
        <option value="error">Error</option>
      </select>
      {(model || status) && (
        <Button variant="ghost" size="sm" onClick={onReset}>
          Clear filters
        </Button>
      )}
    </div>
  );
}
