// Proxies /sysadmin/* to the Django admin on the API, preserving the exact
// path (trailing slash included — vercel.json-style rewrites drop it and
// Django admin's catch-all then 302-loops).
import { NextRequest } from "next/server";

const API = process.env.API_INTERNAL_URL ?? "http://localhost:8001";
const HOP = new Set([
  "connection", "keep-alive", "transfer-encoding", "upgrade",
  "proxy-authenticate", "proxy-authorization", "te", "trailer", "host",
  "content-length", "content-encoding",
]);

async function proxy(req: NextRequest) {
  const url = new URL(req.url);
  const upstream = `${API}${url.pathname}${url.search}`;

  const headers = new Headers();
  req.headers.forEach((v, k) => {
    if (!HOP.has(k.toLowerCase())) headers.set(k, v);
  });

  // Buffer the body and set an explicit length. Streaming here makes undici use
  // chunked transfer-encoding, which Django's WSGI dev server cannot parse; the
  // POST then arrives empty and admin correctly reports "CSRF token missing".
  const body = ["GET", "HEAD"].includes(req.method)
    ? undefined
    : Buffer.from(await req.arrayBuffer());
  if (body) headers.set("content-length", String(body.byteLength));

  const res = await fetch(upstream, {
    method: req.method,
    headers,
    body,
    redirect: "manual",
    cache: "no-store",
  });

  const out = new Headers();
  res.headers.forEach((v, k) => {
    if (k.toLowerCase() === "location") {
      if (v.startsWith(API)) v = v.slice(API.length) || "/"; // keep redirects in-domain
    }
    if (!HOP.has(k.toLowerCase())) out.append(k, v);
  });
  res.headers.getSetCookie?.().forEach((c) => out.append("set-cookie", c));

  return new Response(res.body, { status: res.status, headers: out });
}

export {
  proxy as GET, proxy as POST, proxy as PUT, proxy as PATCH,
  proxy as DELETE, proxy as HEAD, proxy as OPTIONS,
};
