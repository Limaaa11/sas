"use client";

import { useContext } from "react";
import { AuthContext } from "@/contexts/auth-context";

/** Access the current Supabase session/user. Must be used within
 * <AuthProvider> (mounted in app/layout.tsx). */
export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
