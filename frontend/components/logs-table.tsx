"use client";

import { useState } from "react";
import {
  type ColumnDef,
  type SortingState,
  flexRender,
  getCoreRowModel,
  getSortedRowModel,
  useReactTable,
} from "@tanstack/react-table";
import { ArrowUpDown } from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { LogsFilters } from "@/components/logs-filters";
import { useLogsQuery, type LogsFilters as LogsFiltersState } from "@/hooks/use-logs-query";
import type { UsageLog } from "@/types/api";

const columns: ColumnDef<UsageLog>[] = [
  {
    accessorKey: "timestamp",
    header: "Timestamp",
    cell: ({ getValue }) => new Date(getValue<string>()).toLocaleString(),
  },
  { accessorKey: "model", header: "Model" },
  { accessorKey: "provider", header: "Provider" },
  { accessorKey: "tokens_input", header: "In" },
  { accessorKey: "tokens_output", header: "Out" },
  {
    accessorKey: "cost_usd",
    header: "Cost",
    cell: ({ getValue }) => {
      const cost = getValue<number>();
      return (
        <button
          type="button"
          title="Click to copy"
          className="hover:underline"
          onClick={() => void navigator.clipboard.writeText(cost.toFixed(4))}
        >
          ${cost.toFixed(4)}
        </button>
      );
    },
  },
  {
    accessorKey: "status",
    header: "Status",
    cell: ({ getValue }) => {
      const status = getValue<string>();
      return (
        <span
          className={cn(
            "rounded-full px-2 py-0.5 text-xs font-medium",
            status === "success"
              ? "bg-emerald-500/15 text-emerald-500"
              : "bg-destructive/15 text-destructive"
          )}
        >
          {status}
        </span>
      );
    },
  },
];

export function LogsTable({ projectId }: { projectId: string }) {
  const [page, setPage] = useState(1);
  const [model, setModel] = useState("");
  const [status, setStatus] = useState<"" | "success" | "error">("");
  const [sorting, setSorting] = useState<SortingState>([]);

  const filters: LogsFiltersState = {
    page,
    limit: 100,
    model: model || undefined,
    status: status || undefined,
  };

  const { data, isLoading, isError, isFetching } = useLogsQuery(projectId, filters);

  // Sorts only the currently loaded page — the backend's GET
  // /v1/projects/{id}/usage/logs endpoint doesn't accept a `sort` param yet,
  // so true server-side sort across pages isn't available.
  const table = useReactTable({
    data: data?.logs ?? [],
    columns,
    state: { sorting },
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
  });

  const totalPages = data ? Math.max(1, Math.ceil(data.total / data.per_page)) : 1;

  return (
    <div className="space-y-4">
      <LogsFilters
        model={model}
        status={status}
        onModelChange={(value) => {
          setModel(value);
          setPage(1);
        }}
        onStatusChange={(value) => {
          setStatus(value);
          setPage(1);
        }}
        onReset={() => {
          setModel("");
          setStatus("");
          setPage(1);
        }}
      />

      <div className="overflow-x-auto rounded-lg border border-border">
        <table className="w-full text-sm">
          <thead className="border-b border-border bg-muted/50">
            {table.getHeaderGroups().map((headerGroup) => (
              <tr key={headerGroup.id}>
                {headerGroup.headers.map((header) => (
                  <th key={header.id} className="px-4 py-2 text-left font-medium">
                    <button
                      type="button"
                      className="flex items-center gap-1"
                      onClick={header.column.getToggleSortingHandler()}
                    >
                      {flexRender(header.column.columnDef.header, header.getContext())}
                      <ArrowUpDown className="h-3 w-3 opacity-50" />
                    </button>
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody>
            {isLoading ? (
              <tr>
                <td
                  colSpan={columns.length}
                  className="px-4 py-8 text-center text-muted-foreground"
                >
                  Loading...
                </td>
              </tr>
            ) : isError ? (
              <tr>
                <td colSpan={columns.length} className="px-4 py-8 text-center text-destructive">
                  Failed to load logs.
                </td>
              </tr>
            ) : table.getRowModel().rows.length === 0 ? (
              <tr>
                <td
                  colSpan={columns.length}
                  className="px-4 py-8 text-center text-muted-foreground"
                >
                  No usage logs yet.
                </td>
              </tr>
            ) : (
              table.getRowModel().rows.map((row) => (
                <tr
                  key={row.id}
                  className="border-b border-border last:border-0 hover:bg-muted/50"
                  title={`Request ${row.original.id}`}
                >
                  {row.getVisibleCells().map((cell) => (
                    <td key={cell.id} className="px-4 py-2">
                      {flexRender(cell.column.columnDef.cell, cell.getContext())}
                    </td>
                  ))}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      <div className="flex items-center justify-between text-sm text-muted-foreground">
        <span>
          Page {page} of {totalPages} {isFetching && "· refreshing..."}
        </span>
        <div className="flex gap-2">
          <Button
            variant="outline"
            size="sm"
            disabled={page <= 1}
            onClick={() => setPage((p) => Math.max(1, p - 1))}
          >
            Previous
          </Button>
          <Button
            variant="outline"
            size="sm"
            disabled={page >= totalPages}
            onClick={() => setPage((p) => p + 1)}
          >
            Next
          </Button>
        </div>
      </div>
    </div>
  );
}
