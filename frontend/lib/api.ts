"use client";

// Access tokens live only in module memory. Refresh tokens live exclusively in
// HttpOnly SameSite cookies set by the API, so XSS cannot exfiltrate them.
let memoryAccessToken: string | null = null;
let ownerBackupAccess: string | null = null;
let refreshPromise: Promise<string | null> | null = null;

const LEGACY_KEYS = ["unimass_access", "unimass_refresh", "unimass_owner_access", "unimass_owner_refresh"];

function clearLegacyTokenStorage() {
  try {
    LEGACY_KEYS.forEach((k) => localStorage.removeItem(k));
  } catch {}
}

export function saveTokens(access: string, _refresh?: string) {
  memoryAccessToken = access;
  clearLegacyTokenStorage();
}

export function clearTokens() {
  memoryAccessToken = null;
  ownerBackupAccess = null;
  clearLegacyTokenStorage();
  if (typeof window !== "undefined") {
    // Fire-and-forget: blacklists the refresh cookie server-side and clears the
    // HttpOnly cookies, which JavaScript cannot delete directly.
    fetch("/api/v1/auth/logout", { method: "POST", credentials: "same-origin" }).catch(() => {});
  }
}

export function getToken() {
  return memoryAccessToken;
}

async function refresh(): Promise<string | null> {
  if (refreshPromise) return refreshPromise;
  refreshPromise = (async () => {
    const res = await fetch("/api/v1/auth/token/refresh", {
      method: "POST",
      credentials: "same-origin",
      headers: { "Content-Type": "application/json" },
      body: "{}",
    });
    if (!res.ok) return null;
    const data = await res.json();
    memoryAccessToken = data.access || null;
    clearLegacyTokenStorage();
    return memoryAccessToken;
  })().finally(() => {
    refreshPromise = null;
  });
  return refreshPromise;
}

async function ensureToken(): Promise<string | null> {
  return getToken() || await refresh();
}

export async function bootstrapAuth(): Promise<boolean> {
  return Boolean(await ensureToken());
}

function redirectToLogin() {
  if (typeof window !== "undefined" &&
      !location.pathname.startsWith("/login") &&
      !location.pathname.startsWith("/claim")) {
    location.href = "/login";
  }
}

export function backupOwnerTokens() {
  ownerBackupAccess = memoryAccessToken;
}

export function hasOwnerBackup() {
  return !!ownerBackupAccess;
}

export function restoreOwnerTokens() {
  if (!ownerBackupAccess) return false;
  memoryAccessToken = ownerBackupAccess;
  ownerBackupAccess = null;
  return true;
}

export async function textApi(path: string): Promise<string> {
  let token = await ensureToken();
  if (!token) {
    clearTokens();
    redirectToLogin();
    throw new Error("unauthorized");
  }
  const url = `/api${path.replace(/\/+$/, "")}`;
  let res = await fetch(url, {
    credentials: "same-origin",
    headers: { Authorization: `Bearer ${token}` },
  });
  if (res.status === 401) {
    token = await refresh();
    if (token) res = await fetch(url, {
      credentials: "same-origin",
      headers: { Authorization: `Bearer ${token}` },
    });
  }
  if (!res.ok) throw new Error(`${res.status}: ${await res.text()}`);
  return res.text();
}

export async function uploadApi(path: string, file: File, extra: Record<string, string> = {}) {
  let token = await ensureToken();
  const fd = new FormData();
  fd.append("file", file);
  Object.entries(extra).forEach(([k, v]) => fd.append(k, v));
  const url = `/api${path.replace(/\/+$/, "")}`;
  const send = (t: string | null) => fetch(url, {
    method: "POST", credentials: "same-origin", body: fd,
    headers: t ? { Authorization: `Bearer ${t}` } : {},
  });
  let res = await send(token);
  if (res.status === 401) {
    token = await refresh();
    if (token) res = await send(token);
  }
  if (!res.ok) throw new Error(`${res.status}: ${await res.text()}`);
  return res.json();
}

export async function downloadApi(path: string, fallbackName: string) {
  let token = await ensureToken();
  const url = `/api${path.replace(/\/+$/, "")}`;
  const send = (t: string | null) => fetch(url, {
    credentials: "same-origin",
    headers: t ? { Authorization: `Bearer ${t}` } : {},
  });
  let res = await send(token);
  if (res.status === 401) {
    token = await refresh();
    if (token) res = await send(token);
  }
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
  let token = await ensureToken();
  if (!token) {
    clearTokens();
    redirectToLogin();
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
  if (res.status === 401) {
    token = await refresh();
    if (token) res = await doFetch(token);
  }
  if (res.status === 401) {
    clearTokens();
    redirectToLogin();
    throw new Error("unauthorized");
  }
  if (!res.ok) throw new Error(`${res.status}: ${await res.text()}`);
  return res.json();
}
