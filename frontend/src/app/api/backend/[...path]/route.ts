import { NextRequest, NextResponse } from "next/server";

const ALLOWED_EXACT = new Set(["api/v1/organizations"]);
const TENANT_RESOURCE = /^api\/v1\/organizations\/[0-9a-f-]{36}\/(projects|applications|incidents|service-requests|maintenance-plans|crm-contacts|crm-opportunities|monitoring-events|tasks|milestones|deliverables|decisions|approval-requests|ai-agent-runs|ai-approval-requests|alert-rules)$/i;
const VICTOR_CHAT = /^api\/v1\/organizations\/[0-9a-f-]{36}\/victor\/chat$/i;

async function proxy(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> },
  method: "GET" | "POST" | "PATCH"
) {
  const { path } = await context.params;
  const endpoint = path.join("/").replace(/\/$/, "");
  const isVictorChat = VICTOR_CHAT.test(endpoint);
  const isAllowed = ALLOWED_EXACT.has(endpoint) || TENANT_RESOURCE.test(endpoint) || isVictorChat;
  const allowedWrite = method === "POST"
    ? isVictorChat || endpoint.endsWith("/projects") || endpoint.endsWith("/alert-rules") || endpoint.endsWith("/tasks")
    : method === "PATCH"
      ? endpoint.endsWith("/incidents") || endpoint.endsWith("/ai-approval-requests") || endpoint.endsWith("/tasks")
      : true;
  if (!isAllowed || !allowedWrite || (isVictorChat && method !== "POST")) {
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
    const body = method === "GET" ? undefined : await request.text();
    const upstream = await fetch(target, {
      method,
      headers: {
        Authorization: authorization,
        Accept: "application/json",
        ...(method !== "GET" ? { "Content-Type": "application/json" } : {})
      },
      body,
      cache: "no-store"
    });
    const responseBody = await upstream.text();
    return new NextResponse(responseBody, {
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

export async function GET(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  return proxy(request, context, "GET");
}
export async function POST(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  return proxy(request, context, "POST");
}
export async function PATCH(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  return proxy(request, context, "PATCH");
}
