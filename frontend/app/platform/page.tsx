"use client";

import { useEffect, useState } from "react";

import { api, saveTokens } from "@/lib/api";

type Tenant = {
  id: string; name: string; code: string; status: string; plan: string;
  contact_email: string; created_at: string;
  stats?: { users: number; employees: number; records: number; verified_records: number };
};
type Quote = {
  id: string; university_name: string; contact_name: string; email: string;
  phone: string; faculty_count: number | null; message: string; status: string; created_at: string;
};

export default function PlatformPage() {
  const [tab, setTab] = useState<"unis" | "quotes">("unis");
  const [tenants, setTenants] = useState<Tenant[]>([]);
  const [quotes, setQuotes] = useState<Quote[]>([]);
  const [err, setErr] = useState("");
  const [form, setForm] = useState({ name: "", code: "", admin_email: "", admin_name: "", plan: "trial" });
  const [cred, setCred] = useState<any>(null);
  const [busy, setBusy] = useState(false);
  const [inspect, setInspect] = useState<any>(null);
  const [imp, setImp] = useState<any>(null);

  const load = () => {
    api<{ results: Tenant[] }>("/v1/platform/tenants/").then((r) => setTenants(r.results)).catch((e) => setErr(e.message));
    api<{ results: Quote[] }>("/v1/platform/quotes/").then((r) => setQuotes(r.results)).catch(() => {});
  };
  useEffect(() => { load(); }, []);

  const create = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true); setErr("");
    try {
      const t = await api<any>("/v1/platform/tenants/", { method: "POST", body: JSON.stringify(form) });
      setCred(t.admin_credentials);
      setForm({ name: "", code: "", admin_email: "", admin_name: "", plan: "trial" });
      await load();
    } catch (ex: any) { setErr(ex.message); } finally { setBusy(false); }
  };

  const patch = async (id: string, body: any) => {
    await api(`/v1/platform/tenants/${id}/`, { method: "PATCH", body: JSON.stringify(body) }).catch((ex) => setErr(ex.message));
    await load();
  };

  const openInspect = async (t: Tenant) => {
    const d = await api<any>(`/v1/platform/tenants/${t.id}/inspect/`).catch((ex) => { setErr(ex.message); return null; });
    if (d) setInspect(d);
  };

  const impersonate = async (t: Tenant) => {
    const d = await api<any>(`/v1/platform/tenants/${t.id}/impersonate/`, { method: "POST", body: "{}" })
      .catch((ex) => { setErr(ex.message); return null; });
    if (d) setImp(d);
  };

  const enterTenant = () => {
    // enter the university as its admin — support session, expires in 2h
    saveTokens(imp.access, imp.access);
    location.href = "/";
  };

  const patchQuote = async (id: string, status: string) => {
    await api(`/v1/platform/quotes/${id}/`, { method: "PATCH", body: JSON.stringify({ status }) }).catch(() => {});
    await load();
  };

  const inp = (k: keyof typeof form, ph: string, type = "text") => (
    <input className="um-input" type={type} placeholder={ph} value={form[k]}
      onChange={(e) => setForm({ ...form, [k]: e.target.value })} required={k !== "admin_name"} />
  );

  const newQuotes = quotes.filter((q) => q.status === "NEW").length;

  return (
    <div className="um-page">
      <div className="um-pagehead">
        <div>
          <h1 className="um-h1">Platform control</h1>
          <p className="um-sub">Universities, subscriptions, sales pipeline — the owner console.</p>
        </div>
      </div>

      <div className="um-statgrid">
        <div className="um-stat"><strong>{tenants.length}</strong><span>universities</span></div>
        <div className="um-stat"><strong>{tenants.filter((t) => t.status === "ACTIVE").length}</strong><span>active</span></div>
        <div className="um-stat"><strong>{tenants.reduce((a, t) => a + (t.stats?.employees ?? 0), 0)}</strong><span>staff records</span></div>
        <div className="um-stat"><strong>{tenants.reduce((a, t) => a + (t.stats?.records ?? 0), 0)}</strong><span>datapool rows</span></div>
        <div className="um-stat"><strong>{newQuotes}</strong><span>new quote requests</span></div>
      </div>

      {err && <div className="um-card" style={{ borderColor: "var(--um-danger)", color: "var(--um-danger)" }}>{err}</div>}

      {cred && (
        <div className="um-card" style={{ borderColor: "var(--um-ok)" }}>
          <h3 className="um-h3">University provisioned — first admin credentials (shown once)</h3>
          <p>Username: <code>{cred.username}</code> · Email: <code>{cred.email}</code> · Password: <code>{cred.password}</code></p>
          <button className="um-btn" onClick={() => setCred(null)}>I have saved these — dismiss</button>
        </div>
      )}

      {imp && (
        <div className="um-card" style={{ borderColor: "var(--um-accent)" }}>
          <h3 className="um-h3">Enter {imp.tenant}</h3>
          <p>You will enter as <code>{imp.as_email}</code> with that admin's full powers — for support/management. Session expires in {imp.expires_hours}h. Your owner session will be replaced in this browser.</p>
          <div style={{ display: "flex", gap: 8 }}>
            <button className="um-btn um-btn-primary" onClick={enterTenant}>Enter university dashboard</button>
            <button className="um-btn" onClick={() => setImp(null)}>Cancel</button>
          </div>
        </div>
      )}

      <div className="um-tabs">
        <button className={`um-tab${tab === "unis" ? " um-active" : ""}`} onClick={() => setTab("unis")}>Universities</button>
        <button className={`um-tab${tab === "quotes" ? " um-active" : ""}`} onClick={() => setTab("quotes")}>
          Quote requests{newQuotes ? ` (${newQuotes})` : ""}
        </button>
      </div>

      {tab === "unis" && (
        <>
          <div className="um-card">
            <h3 className="um-h3">Provision a university</h3>
            <form onSubmit={create} className="um-grid" style={{ gridTemplateColumns: "repeat(auto-fit,minmax(200px,1fr))", gap: 10 }}>
              {inp("name", "University name")}
              {inp("code", "Tenant code (e.g. uaf)")}
              {inp("admin_email", "First admin email", "email")}
              {inp("admin_name", "Admin full name")}
              <select className="um-input" value={form.plan} onChange={(e) => setForm({ ...form, plan: e.target.value })}>
                <option value="trial">Trial</option>
                <option value="standard">Standard</option>
                <option value="enterprise">Enterprise</option>
              </select>
              <button className="um-btn um-btn-primary" disabled={busy}>{busy ? "Provisioning…" : "Create university"}</button>
            </form>
          </div>

          <div className="um-card">
            <table className="um-table">
              <thead>
                <tr><th>University</th><th>Status</th><th>Plan</th><th>Staff</th><th>Users</th><th>Records</th><th>Verified</th><th>Manage</th></tr>
              </thead>
              <tbody>
                {tenants.map((t) => (
                  <>
                    <tr key={t.id}>
                      <td><strong>{t.name}</strong><br /><small>{t.contact_email}</small></td>
                      <td>
                        <select className="um-input" value={t.status} onChange={(e) => patch(t.id, { status: e.target.value })}>
                          {["TRIAL", "ACTIVE", "SUSPENDED", "EXPIRED"].map((s) => <option key={s}>{s}</option>)}
                        </select>
                      </td>
                      <td>{t.plan}</td>
                      <td>{t.stats?.employees ?? "—"}</td>
                      <td>{t.stats?.users ?? "—"}</td>
                      <td>{t.stats?.records ?? "—"}</td>
                      <td>{t.stats?.verified_records ?? "—"}</td>
                      <td style={{ whiteSpace: "nowrap" }}>
                        <button className="um-btn" onClick={() => openInspect(t)}>Inspect</button>{" "}
                        <button className="um-btn" onClick={() => impersonate(t)}>Enter</button>
                      </td>
                    </tr>
                    {inspect && inspect.tenant.id === t.id && (
                      <tr key={t.id + "-inspect"}>
                        <td colSpan={8} style={{ background: "color-mix(in srgb, var(--um-accent) 5%, transparent)" }}>
                          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                            <h4 className="um-h3" style={{ margin: 0 }}>Inside {t.name}</h4>
                            <button className="um-btn" onClick={() => setInspect(null)}>Close</button>
                          </div>
                          <div className="um-statgrid" style={{ marginTop: 10 }}>
                            <div className="um-stat"><strong>{inspect.pending_tasks}</strong><span>pending approvals</span></div>
                            <div className="um-stat"><strong>{inspect.sars}</strong><span>SAR records</span></div>
                            {Object.entries(inspect.role_distribution).slice(0, 4).map(([r, n]) => (
                              <div className="um-stat" key={r}><strong>{String(n)}</strong><span>{r.toLowerCase()} users</span></div>
                            ))}
                          </div>
                          <h4 className="um-h3">Registers</h4>
                          <table className="um-table">
                            <thead><tr><th>Register</th><th>Status breakdown</th></tr></thead>
                            <tbody>
                              {Object.entries(inspect.registers).map(([reg, rows]: any) => (
                                <tr key={reg}>
                                  <td>{reg}</td>
                                  <td>{Object.entries(rows).map(([s, n]) => `${s}: ${n}`).join(" · ") || "empty"}</td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                          <h4 className="um-h3" style={{ marginTop: 10 }}>Recent users</h4>
                          <table className="um-table">
                            <thead><tr><th>User</th><th>Email</th><th>Last login</th></tr></thead>
                            <tbody>
                              {inspect.recent_users.map((u: any) => (
                                <tr key={u.username}>
                                  <td>{u.username}</td><td>{u.email}</td>
                                  <td>{u.last_login ? new Date(u.last_login).toLocaleString() : "never"}</td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </td>
                      </tr>
                    )}
                  </>
                ))}
                {!tenants.length && <tr><td colSpan={8}>No universities yet.</td></tr>}
              </tbody>
            </table>
          </div>
        </>
      )}

      {tab === "quotes" && (
        <div className="um-card">
          <h3 className="um-h3">Sales pipeline — quote requests from the landing page</h3>
          <table className="um-table">
            <thead><tr><th>University</th><th>Contact</th><th>Faculty</th><th>Message</th><th>Received</th><th>Status</th></tr></thead>
            <tbody>
              {quotes.map((q) => (
                <tr key={q.id}>
                  <td><strong>{q.university_name}</strong></td>
                  <td>{q.contact_name}<br /><small>{q.email}{q.phone ? ` · ${q.phone}` : ""}</small></td>
                  <td>{q.faculty_count ?? "—"}</td>
                  <td style={{ maxWidth: 240 }}><small>{q.message || "—"}</small></td>
                  <td><small>{new Date(q.created_at).toLocaleDateString()}</small></td>
                  <td>
                    <select className="um-input" value={q.status} onChange={(e) => patchQuote(q.id, e.target.value)}>
                      {["NEW", "CONTACTED", "NEGOTIATING", "CLOSED", "REJECTED"].map((s) => <option key={s}>{s}</option>)}
                    </select>
                  </td>
                </tr>
              ))}
              {!quotes.length && <tr><td colSpan={6}>No quote requests yet — they arrive from the landing page form.</td></tr>}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
