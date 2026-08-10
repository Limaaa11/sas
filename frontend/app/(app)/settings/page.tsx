"use client";

import { useEffect } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { z } from "zod";
import { ApiKeysPanel } from "@/components/api-keys-panel";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiFetch } from "@/lib/api";
import { useProjects } from "@/hooks/use-projects";
import type { Project } from "@/types/api";

const settingsSchema = z.object({
  name: z.string().min(1, "Required"),
  monthly_budget_usd: z.coerce.number().min(0, "Must be positive"),
});

type SettingsForm = z.infer<typeof settingsSchema>;

export default function SettingsPage() {
  const { data: projects, isLoading, isError, refetch } = useProjects();
  const project = projects?.[0];

  if (isLoading) {
    return <div className="h-24 max-w-lg animate-pulse rounded-lg bg-muted" />;
  }

  if (isError) {
    return (
      <div className="max-w-lg rounded-md border border-destructive/50 bg-destructive/10 p-4 text-sm text-destructive">
        Failed to load your projects.
        <Button variant="outline" size="sm" className="ml-3" onClick={() => refetch()}>
          Retry
        </Button>
      </div>
    );
  }

  if (!project) {
    return <CreateProjectForm />;
  }

  return <ProjectSettingsForm project={project} />;
}

function CreateProjectForm() {
  const queryClient = useQueryClient();
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<SettingsForm>({
    resolver: zodResolver(settingsSchema),
    defaultValues: { name: "", monthly_budget_usd: 0 },
  });

  const mutation = useMutation({
    mutationFn: (values: SettingsForm) =>
      apiFetch<Project>("projects", {
        method: "POST",
        body: JSON.stringify(values),
      }),
    onSuccess: (created) => {
      queryClient.setQueryData<Project[]>(["projects"], (prev) => [...(prev ?? []), created]);
    },
  });

  return (
    <div className="max-w-lg space-y-6">
      <h1 className="text-xl font-semibold">Create your first project</h1>

      <Card>
        <CardHeader>
          <CardTitle>New project</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit((values) => mutation.mutate(values))} className="space-y-4">
            <div>
              <label className="mb-1 block text-sm font-medium">Project name</label>
              <input
                {...register("name")}
                placeholder="My App"
                className="w-full rounded-md border border-border bg-background px-3 py-2 text-sm"
              />
              {errors.name && (
                <p className="mt-1 text-xs text-destructive">{errors.name.message}</p>
              )}
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium">Monthly budget (USD)</label>
              <input
                type="number"
                step="0.01"
                {...register("monthly_budget_usd")}
                placeholder="100.00"
                className="w-full rounded-md border border-border bg-background px-3 py-2 text-sm"
              />
              {errors.monthly_budget_usd && (
                <p className="mt-1 text-xs text-destructive">{errors.monthly_budget_usd.message}</p>
              )}
            </div>

            <Button type="submit" disabled={mutation.isPending}>
              {mutation.isPending ? "Creating..." : "Create project"}
            </Button>
            {mutation.isError && (
              <p className="text-xs text-destructive">Failed to create project. Try again.</p>
            )}
          </form>
        </CardContent>
      </Card>
    </div>
  );
}

function ProjectSettingsForm({ project }: { project: Project }) {
  const queryClient = useQueryClient();
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isDirty },
  } = useForm<SettingsForm>({
    resolver: zodResolver(settingsSchema),
    defaultValues: { name: project.name, monthly_budget_usd: project.monthly_budget_usd },
  });

  // Re-sync the form if the underlying project data changes (e.g. after a
  // background refetch) while the user hasn't started editing.
  useEffect(() => {
    if (!isDirty) reset({ name: project.name, monthly_budget_usd: project.monthly_budget_usd });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [project.id, project.name, project.monthly_budget_usd]);

  const mutation = useMutation({
    mutationFn: (values: SettingsForm) =>
      apiFetch<Project>(`projects/${project.id}`, {
        method: "PATCH",
        body: JSON.stringify(values),
      }),
    onSuccess: (updated) => {
      queryClient.setQueryData<Project[]>(["projects"], (prev) =>
        prev?.map((p) => (p.id === updated.id ? updated : p))
      );
    },
  });

  return (
    <div className="max-w-lg space-y-6">
      <h1 className="text-xl font-semibold">Project settings</h1>

      <Card>
        <CardHeader>
          <CardTitle>General</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit((values) => mutation.mutate(values))} className="space-y-4">
            <div>
              <label className="mb-1 block text-sm font-medium">Project name</label>
              <input
                {...register("name")}
                className="w-full rounded-md border border-border bg-background px-3 py-2 text-sm"
              />
              {errors.name && (
                <p className="mt-1 text-xs text-destructive">{errors.name.message}</p>
              )}
            </div>

            <div>
              <label className="mb-1 block text-sm font-medium">Monthly budget (USD)</label>
              <input
                type="number"
                step="0.01"
                {...register("monthly_budget_usd")}
                className="w-full rounded-md border border-border bg-background px-3 py-2 text-sm"
              />
              {errors.monthly_budget_usd && (
                <p className="mt-1 text-xs text-destructive">{errors.monthly_budget_usd.message}</p>
              )}
            </div>

            <Button type="submit" disabled={mutation.isPending}>
              {mutation.isPending ? "Saving..." : "Save changes"}
            </Button>
            {mutation.isSuccess && <p className="text-xs text-muted-foreground">Saved.</p>}
            {mutation.isError && (
              <p className="text-xs text-destructive">Failed to save. Try again.</p>
            )}
          </form>
        </CardContent>
      </Card>

      <ApiKeysPanel projectId={project.id} />
    </div>
  );
}
