"use client";

const TOKEN_KEY = "unimass_access";
const REFRESH_KEY = "unimass_refresh";

export function saveTokens(access: string, refresh: string) {
  localStorage.setItem(TOKEN_KEY, access);
  localStorage.setItem(REFRESH_KEY, refresh);
}

export function clearTokens() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(REFRESH_KEY);
}

export function getToken() {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(TOKEN_KEY);
}

async function refresh(): Promise<string | null> {
  const r = localStorage.getItem(REFRESH_KEY);
  if (!r) return null;
  const res = await fetch("/api/v1/auth/token/refresh/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh: r }),
  });
  if (!res.ok) return null;
  const data = await res.json();
  localStorage.setItem(TOKEN_KEY, data.access);
  return data.access;
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  let token = getToken();
  const doFetch = (t: string | null) =>
    fetch(`/api${path}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...(t ? { Authorization: `Bearer ${t}` } : {}),
        ...(init.headers ?? {}),
      },
    });
  let res = await doFetch(token);
  if (res.status === 401 && token) {
    token = await refresh();
    if (token) res = await doFetch(token);
  }
  if (res.status === 401) {
    clearTokens();
    if (typeof window !== "undefined" && !location.pathname.startsWith("/login"))
      location.href = "/login";
    throw new Error("unauthorized");
  }
  if (!res.ok) throw new Error(`${res.status}: ${await res.text()}`);
  return res.json();
}
