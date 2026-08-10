"use client";

import { Github } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useAuth } from "@/hooks/use-auth";

export default function LoginPage() {
  const { signInWithGitHub, isLoading } = useAuth();

  return (
    <main className="flex min-h-screen items-center justify-center px-6">
      <Card className="w-full max-w-sm">
        <CardHeader>
          <CardTitle className="text-center text-lg text-foreground">
            Sign in to LLM-Guard
          </CardTitle>
        </CardHeader>
        <CardContent>
          <Button className="w-full" disabled={isLoading} onClick={() => void signInWithGitHub()}>
            <Github className="mr-2 h-4 w-4" />
            Sign in with GitHub
          </Button>
        </CardContent>
      </Card>
    </main>
  );
}
