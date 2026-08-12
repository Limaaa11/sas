"use client";

import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Copy, KeyRound, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { apiFetch } from "@/lib/api";
import type { ApiKey, ApiKeyCreated } from "@/types/api";

function formatDate(value: string | null) {
  if (!value) return "Never";
  return new Date(value).toLocaleDateString();
}

type CopyTarget = "key" | "hmac_secret";

export function ApiKeysPanel({ projectId }: { projectId: string }) {
  const queryClient = useQueryClient();
  const [revealedKey, setRevealedKey] = useState<ApiKeyCreated | null>(null);
  const [copied, setCopied] = useState<CopyTarget | null>(null);
  const [confirmingRevoke, setConfirmingRevoke] = useState<string | null>(null);

  const {
    data: keys,
    isLoading,
    isError,
  } = useQuery({
    queryKey: ["api-keys", projectId],
    queryFn: () => apiFetch<ApiKey[]>(`projects/${projectId}/keys`),
  });

  const createMutation = useMutation({
    mutationFn: () => apiFetch<ApiKeyCreated>(`projects/${projectId}/keys`, { method: "POST" }),
    onSuccess: (created) => {
      setRevealedKey(created);
      queryClient.invalidateQueries({ queryKey: ["api-keys", projectId] });
    },
  });

  const revokeMutation = useMutation({
    mutationFn: (keyId: string) =>
      apiFetch<void>(`projects/${projectId}/keys/${keyId}`, { method: "DELETE" }),
    onSuccess: () => {
      setConfirmingRevoke(null);
      queryClient.invalidateQueries({ queryKey: ["api-keys", projectId] });
    },
  });

  const handleCopy = async (target: CopyTarget) => {
    if (!revealedKey) return;
    await navigator.clipboard.writeText(revealedKey[target]);
    setCopied(target);
    setTimeout(() => setCopied(null), 2000);
  };

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between space-y-0">
        <CardTitle>API Keys</CardTitle>
        <Button
          size="sm"
          onClick={() => createMutation.mutate()}
          disabled={createMutation.isPending}
        >
          {createMutation.isPending ? "Creating..." : "Create key"}
        </Button>
      </CardHeader>
      <CardContent className="space-y-4">
        {createMutation.isError && (
          <p className="text-xs text-destructive">Failed to create key. Try again.</p>
        )}

        {revealedKey && (
          <div className="space-y-3 rounded-md border border-amber-500/50 bg-amber-500/10 p-3">
            <p className="text-xs font-medium text-amber-500">
              Copy these now — you won&apos;t be able to see them again.
            </p>

            <div className="space-y-1">
              <p className="text-xs text-muted-foreground">API key ({"FINOPS_API_KEY"})</p>
              <div className="flex items-center gap-2">
                <code className="flex-1 overflow-x-auto rounded bg-background px-2 py-1.5 text-xs">
                  {revealedKey.key}
                </code>
                <Button variant="outline" size="sm" onClick={() => void handleCopy("key")}>
                  {copied === "key" ? (
                    <Check className="h-3.5 w-3.5" />
                  ) : (
                    <Copy className="h-3.5 w-3.5" />
                  )}
                </Button>
              </div>
            </div>

            <div className="space-y-1">
              <p className="text-xs text-muted-foreground">
                Signing secret ({"FINOPS_HMAC_SECRET"})
              </p>
              <div className="flex items-center gap-2">
                <code className="flex-1 overflow-x-auto rounded bg-background px-2 py-1.5 text-xs">
                  {revealedKey.hmac_secret}
                </code>
                <Button variant="outline" size="sm" onClick={() => void handleCopy("hmac_secret")}>
                  {copied === "hmac_secret" ? (
                    <Check className="h-3.5 w-3.5" />
                  ) : (
                    <Copy className="h-3.5 w-3.5" />
                  )}
                </Button>
              </div>
              <p className="text-xs text-muted-foreground">
                Optional — signs SDK requests so a tampered request in transit is rejected. The SDK
                works without it, unsigned.
              </p>
            </div>

            <Button variant="ghost" size="sm" onClick={() => setRevealedKey(null)}>
              Done
            </Button>
          </div>
        )}

        {isLoading && <div className="h-16 animate-pulse rounded-md bg-muted" />}
        {isError && <p className="text-sm text-destructive">Failed to load API keys.</p>}

        {keys && keys.length === 0 && (
          <p className="flex items-center gap-2 text-sm text-muted-foreground">
            <KeyRound className="h-4 w-4" />
            No API keys yet. Create one to start sending usage from the SDK.
          </p>
        )}

        {keys && keys.length > 0 && (
          <ul className="divide-y divide-border">
            {keys.map((key) => (
              <li key={key.id} className="flex items-center justify-between py-3 text-sm">
                <div>
                  <p className="font-mono">{key.key_prefix}…</p>
                  <p className="text-xs text-muted-foreground">
                    Created {formatDate(key.created_at)} · Last used {formatDate(key.last_used_at)}
                  </p>
                </div>
                {confirmingRevoke === key.id ? (
                  <div className="flex items-center gap-2">
                    <span className="text-xs text-destructive">
                      {revokeMutation.isError && revokeMutation.variables === key.id
                        ? "Failed to revoke. Try again?"
                        : "Revoke this key?"}
                    </span>
                    <Button
                      variant="destructive"
                      size="sm"
                      onClick={() => revokeMutation.mutate(key.id)}
                      disabled={revokeMutation.isPending}
                    >
                      Confirm
                    </Button>
                    <Button variant="ghost" size="sm" onClick={() => setConfirmingRevoke(null)}>
                      Cancel
                    </Button>
                  </div>
                ) : (
                  <Button variant="ghost" size="sm" onClick={() => setConfirmingRevoke(key.id)}>
                    <Trash2 className="h-3.5 w-3.5" />
                  </Button>
                )}
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}
