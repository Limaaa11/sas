/** Thin client for the same-origin /api/proxy/* route, which forwards to the
 * FastAPI backend with the Supabase session JWT attached server-side (see
 * app/api/proxy/[...path]/route.ts). Never call BACKEND_API_URL directly
 * from client code -- it's not exposed to the browser on purpose. */

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(`/api/proxy/${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init.headers },
  });

  if (!response.ok) {
    const body = await response.text();
    throw new ApiError(response.status, body || response.statusText);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}
