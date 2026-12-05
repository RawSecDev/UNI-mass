"use client";

const TOKEN_KEY = "unimass_access";
const REFRESH_KEY = "unimass_refresh";

function setCookie(name: string, value: string, days = 7) {
  document.cookie = `${name}=${encodeURIComponent(value)}; path=/; SameSite=Lax; max-age=${days * 86400}`;
}

function delCookie(name: string) {
  document.cookie = `${name}=; path=/; max-age=0`;
}

export function saveTokens(access: string, refresh: string) {
  try {
    localStorage.setItem(TOKEN_KEY, access);
    localStorage.setItem(REFRESH_KEY, refresh);
  } catch {}
  setCookie(TOKEN_KEY, access);
  setCookie(REFRESH_KEY, refresh);
}

export function clearTokens() {
  try {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(REFRESH_KEY);
  } catch {}
  delCookie(TOKEN_KEY);
  delCookie(REFRESH_KEY);
}

export function getToken() {
  if (typeof window === "undefined") return null;
  try {
    return (
      localStorage.getItem(TOKEN_KEY) ||
      document.cookie
        .split("; ")
        .find((c) => c.startsWith(TOKEN_KEY + "="))
        ?.split("=")[1] ||
      null
    );
  } catch {
    return null;
  }
}

async function refresh(): Promise<string | null> {
  let r: string | null = null;
  try {
    r =
      localStorage.getItem(REFRESH_KEY) ||
      document.cookie
        .split("; ")
        .find((c) => c.startsWith(REFRESH_KEY + "="))
        ?.split("=")[1] ||
      null;
  } catch {}
  if (!r) return null;
  const res = await fetch("/api/v1/auth/token/refresh", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh: decodeURIComponent(r) }),
  });
  if (!res.ok) return null;
  const data = await res.json();
  try {
    localStorage.setItem(TOKEN_KEY, data.access);
  } catch {}
  setCookie(TOKEN_KEY, data.access);
  return data.access;
}

export function backupOwnerTokens() {
  try {
    const a = localStorage.getItem(TOKEN_KEY), r = localStorage.getItem(REFRESH_KEY);
    if (a) localStorage.setItem("unimass_owner_access", a);
    if (r) localStorage.setItem("unimass_owner_refresh", r);
  } catch {}
}

export function hasOwnerBackup() {
  try { return !!localStorage.getItem("unimass_owner_access"); } catch { return false; }
}

export function restoreOwnerTokens() {
  try {
    const a = localStorage.getItem("unimass_owner_access");
    const r = localStorage.getItem("unimass_owner_refresh") || a;
    if (!a || !r) return false;
    saveTokens(a, r);
    localStorage.removeItem("unimass_owner_access");
    localStorage.removeItem("unimass_owner_refresh");
    return true;
  } catch { return false; }
}


export async function textApi(path: string): Promise<string> {
  const token = getToken();
  if (!token) {
    clearTokens();
    if (typeof window !== "undefined" && !location.pathname.startsWith("/login")) location.href = "/login";
    throw new Error("unauthorized");
  }
  const res = await fetch(`/api${path.replace(/\/+$/, "")}`, {
    credentials: "same-origin",
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) throw new Error(`${res.status}: ${await res.text()}`);
  return res.text();
}

export async function uploadApi(path: string, file: File, extra: Record<string, string> = {}) {
  const token = getToken();
  const fd = new FormData();
  fd.append("file", file);
  Object.entries(extra).forEach(([k, v]) => fd.append(k, v));
  const res = await fetch(`/api${path.replace(/\/+$/, "")}`, {
    method: "POST", credentials: "same-origin", body: fd,
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) throw new Error(`${res.status}: ${await res.text()}`);
  return res.json();
}

export async function downloadApi(path: string, fallbackName: string) {
  const token = getToken();
  const res = await fetch(`/api${path.replace(/\/+$/, "")}`, {
    credentials: "same-origin",
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (!res.ok) throw new Error(`${res.status}: ${await res.text()}`);
  const blob = await res.blob();
  const cd = res.headers.get("Content-Disposition") || "";
  const match = /filename="?([^";]+)"?/.exec(cd);
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = match?.[1] || fallbackName;
  a.click();
  URL.revokeObjectURL(a.href);
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  let token = getToken();
  if (!token && typeof window !== "undefined") {
    clearTokens();
    if (!location.pathname.startsWith("/login") && !location.pathname.startsWith("/claim"))
      location.href = "/login";
    throw new Error("unauthorized");
  }
  const url = `/api${path.replace(/\/+$/, "")}`; // canonical = slashless; Django middleware restores it
  const doFetch = (t: string | null) =>
    fetch(url, {
      ...init,
      credentials: "same-origin",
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
