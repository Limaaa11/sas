import { createServerClient } from "@supabase/ssr";
import { cookies } from "next/headers";

/** Server-side Supabase client for Route Handlers and Server Components.
 * Reads/writes the session cookie via next/headers' cookies(). Cookie writes
 * only succeed from a Route Handler or Server Action -- a call from a plain
 * Server Component render is a no-op (see the try/catch below), which is
 * fine here because middleware.ts already refreshes the session cookie on
 * every request. */
export function createClient() {
  const cookieStore = cookies();

  return createServerClient(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!,
    {
      cookies: {
        getAll() {
          return cookieStore.getAll();
        },
        setAll(cookiesToSet) {
          try {
            cookiesToSet.forEach(({ name, value, options }) =>
              cookieStore.set(name, value, options)
            );
          } catch {
            // Called from a Server Component render -- ignore, middleware.ts
            // handles session refresh for that case.
          }
        },
      },
    }
  );
}
