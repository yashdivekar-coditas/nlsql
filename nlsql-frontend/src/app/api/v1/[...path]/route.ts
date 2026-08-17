import { NextRequest, NextResponse } from "next/server";
import { cookies } from "next/headers";

const BACKEND_URL = process.env.BACKEND_URL || "http://localhost:8000";

async function handleProxy(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> }
) {
  const cookieStore = await cookies();
  const token = cookieStore.get("token")?.value;
  const params = await context.params;
  const path = params.path.join("/");

  const searchParams = request.nextUrl.search;
  const targetUrl = `${BACKEND_URL}/api/v1/${path}${searchParams}`;

  const headers = new Headers();
  // Copy headers from incoming request except host & cookie
  for (const [key, value] of request.headers.entries()) {
    const lowerKey = key.toLowerCase();
    if (lowerKey !== "host" && lowerKey !== "cookie" && lowerKey !== "content-length") {
      headers.set(key, value);
    }
  }

  // Inject JWT Auth Header
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  let body: any = null;
  if (request.method !== "GET" && request.method !== "HEAD") {
    const contentType = request.headers.get("content-type") || "";
    if (contentType.includes("application/json")) {
      body = JSON.stringify(await request.json().catch(() => ({})));
    } else {
      body = await request.blob().catch(() => null);
    }
  }

  try {
    const response = await fetch(targetUrl, {
      method: request.method,
      headers,
      body,
    });

    const data = await response.text();
    
    // Pass status and content back to frontend
    const responseHeaders = new Headers();
    const contentType = response.headers.get("content-type");
    if (contentType) {
      responseHeaders.set("content-type", contentType);
    }

    return new NextResponse(data, {
      status: response.status,
      headers: responseHeaders,
    });
  } catch (error) {
    console.error(`Proxy error for ${targetUrl}:`, error);
    return NextResponse.json(
      { detail: "Backend server is unreachable." },
      { status: 502 }
    );
  }
}

export {
  handleProxy as GET,
  handleProxy as POST,
  handleProxy as PUT,
  handleProxy as PATCH,
  handleProxy as DELETE,
};
export const dynamic = "force-dynamic";
export const revalidate = 0;
