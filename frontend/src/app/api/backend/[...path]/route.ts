import { NextRequest, NextResponse } from "next/server";

const ALLOWED_EXACT = new Set(["api/v1/organizations"]);
const TENANT_RESOURCE = /^api\/v1\/organizations\/[0-9a-f-]{36}\/(projects|applications|incidents|service-requests|maintenance-plans|crm-contacts|crm-opportunities|monitoring-events|tasks|milestones|deliverables|decisions|approval-requests|ai-agent-runs|ai-approval-requests)$/i;

export async function GET(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> }
) {
  const { path } = await context.params;
  const endpoint = path.join("/").replace(/\/$/, "");
  if (!ALLOWED_EXACT.has(endpoint) && !TENANT_RESOURCE.test(endpoint)) {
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
