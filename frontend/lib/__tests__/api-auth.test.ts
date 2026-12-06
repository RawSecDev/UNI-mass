import { beforeEach, describe, expect, it, vi } from "vitest";

async function loadApi() {
  vi.resetModules();
  return import("@/lib/api");
}

describe("auth token storage", () => {
  beforeEach(() => {
    const data = new Map<string, string>();
    const storage = {
      getItem: (k: string) => data.get(k) ?? null,
      setItem: (k: string, v: string) => void data.set(k, String(v)),
      removeItem: (k: string) => void data.delete(k),
      clear: () => data.clear(),
    };
    Object.defineProperty(globalThis, "localStorage", { value: storage, configurable: true });
    vi.restoreAllMocks();
  });

  it("keeps tokens out of localStorage and cookies readable to JavaScript", async () => {
    const api = await loadApi();
    api.saveTokens("access-token", "refresh-token");
    expect(api.getToken()).toBe("access-token");
    expect(localStorage.getItem("unimass_access")).toBeNull();
    expect(localStorage.getItem("unimass_refresh")).toBeNull();
    expect(document.cookie).not.toContain("unimass_refresh");
  });

  it("uses the HttpOnly refresh cookie once and stores only the new access token in memory", async () => {
    localStorage.setItem("unimass_refresh", "legacy-refresh");
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(new Response(JSON.stringify({ access: "fresh-access" }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ ok: true }), { status: 200 }));
    vi.stubGlobal("fetch", fetchMock);
    const api = await loadApi();

    await expect(api.api<{ ok: boolean }>("/v1/accounts/me")).resolves.toEqual({ ok: true });
    expect(fetchMock).toHaveBeenNthCalledWith(1, "/api/v1/auth/token/refresh", expect.objectContaining({
      method: "POST",
      credentials: "same-origin",
      body: "{}",
    }));
    expect(api.getToken()).toBe("fresh-access");
    expect(localStorage.getItem("unimass_refresh")).toBeNull();
  });
});
