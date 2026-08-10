import { createBrowserClient } from "@supabase/ssr";

/** Browser-side Supabase client (auth UI, session subscription). Only ever
 * holds the public anon key -- RLS on the Supabase side is what actually
 * scopes access, this key alone grants nothing. */
export function createClient() {
  return createBrowserClient(
    process.env.NEXT_PUBLIC_SUPABASE_URL!,
    process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!
  );
}
