"use client";

import Link from "next/link";
import { LogsTable } from "@/components/logs-table";
import { useProjects } from "@/hooks/use-projects";

// No project switcher yet -- defaults to the user's first project, same as
// the dashboard.
export default function LogsPage() {
  const { data: projects, isLoading, isError } = useProjects();

  if (isLoading) {
    return <div className="h-24 animate-pulse rounded-lg bg-muted" />;
  }

  if (isError) {
    return <p className="text-sm text-destructive">Failed to load your projects.</p>;
  }

  const project = projects?.[0];

  if (!project) {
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
      <h1 className="text-xl font-semibold">Usage logs</h1>
      <LogsTable projectId={project.id} />
    </div>
  );
}
