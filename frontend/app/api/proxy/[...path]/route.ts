import { NextRequest, NextResponse } from "next/server";
import { createClient } from "@/lib/supabase/server";

const BACKEND_API_URL = process.env.BACKEND_API_URL ?? "http://localhost:8000";

/** Proxies /api/proxy/* to the FastAPI backend, attaching the current
 * Supabase session JWT as a Bearer token server-side. The browser never
 * sees the backend URL or holds a token that could be read out of
 * localStorage/JS — it only ever talks to same-origin /api/proxy/*. */
async function handler(request: NextRequest, { params }: { params: { path: string[] } }) {
  const supabase = createClient();
  const {
    data: { session },
  } = await supabase.auth.getSession();

  if (!session) {
    return NextResponse.json({ error: "unauthorized" }, { status: 401 });
  }

  const targetPath = params.path.join("/");
  const search = request.nextUrl.search;
  const targetUrl = `${BACKEND_API_URL}/v1/${targetPath}${search}`;

  const body =
    request.method === "GET" || request.method === "HEAD" ? undefined : await request.text();

  const backendResponse = await fetch(targetUrl, {
    method: request.method,
    headers: {
      Authorization: `Bearer ${session.access_token}`,
      "Content-Type": "application/json",
    },
    body,
  });

  const responseBody = await backendResponse.text();

  // "Null body" statuses (204/205/304) can't carry a body at all -- passing
  // even an empty string throws "Invalid response status code" in the
  // underlying Response constructor. revoke_api_key returns 204, so this
  // isn't hypothetical.
  const isNullBodyStatus = [204, 205, 304].includes(backendResponse.status);

  return new NextResponse(isNullBodyStatus ? null : responseBody, {
    status: backendResponse.status,
    headers: { "Content-Type": backendResponse.headers.get("Content-Type") ?? "application/json" },
  });
}

export { handler as GET, handler as POST, handler as PATCH, handler as DELETE, handler as PUT };
