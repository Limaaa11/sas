# LLM-Guard Dashboard (Next.js 14)

## Setup

```bash
cp .env.local.example .env.local
# fill in NEXT_PUBLIC_SUPABASE_URL, NEXT_PUBLIC_SUPABASE_ANON_KEY, BACKEND_API_URL
npm install
npm run dev
```

## Architecture

- **Auth**: Supabase Auth (GitHub OAuth) via `@supabase/ssr`. `middleware.ts` refreshes the
  session cookie on every request and redirects unauthenticated users away from
  `/dashboard`, `/logs`, `/settings`.
- **API access**: client components never call the FastAPI backend directly. Every request
  goes through `app/api/proxy/[...path]/route.ts`, a same-origin route handler that reads the
  Supabase session server-side and attaches it as `Authorization: Bearer <jwt>` — the backend
  URL and token never reach the browser's JS context.
- **Data fetching**: TanStack Query (`hooks/use-projects.ts`, `use-project-usage.ts`,
  `use-logs-query.ts`) wrapping `lib/api.ts#apiFetch`.
- **Charts**: Tremor (`components/charts/*`).
- **Tables**: TanStack Table v8 (`components/logs-table.tsx`).
- **Styling**: Tailwind + a small set of hand-written shadcn-style primitives in
  `components/ui/` (only `Button` and `Card` exist so far — add more via
  `npx shadcn-ui@latest add <component>` as needed, they're compatible with the
  `lib/utils.ts#cn` + CSS variable setup already in place).

## Known gaps / next steps

- No project switcher yet — `dashboard` and `logs` pages default to the user's first project.
- `LogsTable` column sorting is client-side on the current page only; the backend's
  `GET /v1/projects/{id}/usage/logs` doesn't accept a `sort` param yet.
- The "7-day trend" KPI is computed client-side from `daily_costs` (the backend's
  `UsageSummary` doesn't return a trend field) — accurate for the loaded range, but a
  backend-computed trend would be more robust.
- Not yet run through `npm install` / `npm run build` in this environment — no Node.js
  runtime was available. Please run both locally (or in CI) before merging.
