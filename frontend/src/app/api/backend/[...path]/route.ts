import { NextRequest, NextResponse } from "next/server";

const ALLOWED = new Set([
  "api/v1/organizations",
  "api/v1/projects",
  "api/v1/applications",
  "api/v1/incidents",
  "api/v1/service-requests",
  "api/v1/tasks",
  "api/v1/crm/contacts",
  "api/v1/monitoring/events",
  "api/v1/maintenance/plans",
  "api/v1/platform/pilot/overview"
]);

export async function GET(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> }
) {
  const { path } = await context.params;
  const endpoint = path.join("/").replace(/\/$/, "");
  if (!ALLOWED.has(endpoint)) {
    return NextResponse.json({ detail: "Endpoint not allowed." }, { status: 404 });
  }

  const base = process.env.API_BASE_URL;
  const authorization = request.headers.get("authorization");
  if (!base) return NextResponse.json({ detail: "API_BASE_URL is not configured." }, { status: 503 });
  if (!authorization?.startsWith("Bearer ")) {
    return NextResponse.json({ detail: "Authentication required." }, { status: 401 });
  }

  const target = new URL(`/${endpoint}/`, base);
  request.nextUrl.searchParams.forEach((value, key) => target.searchParams.append(key, value));
  try {
    const upstream = await fetch(target, {
      method: "GET",
      headers: { Authorization: authorization, Accept: "application/json" },
      cache: "no-store"
    });
    const body = await upstream.text();
    return new NextResponse(body, {
      status: upstream.status,
      headers: {
        "Content-Type": upstream.headers.get("content-type") || "application/json",
        "Cache-Control": "no-store"
      }
    });
  } catch {
    return NextResponse.json({ detail: "Django API is unavailable." }, { status: 502 });
  }
}
