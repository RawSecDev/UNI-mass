"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

import { api, backupOwnerTokens, saveTokens } from "@/lib/api";

const STATUS_COLOR: Record<string, string> = {
  ACTIVE: "var(--um-ok)", TRIAL: "var(--um-accent)", SUSPENDED: "var(--um-danger)", EXPIRED: "var(--um-text-dim)",
};

export default function TenantDashboard() {
  const { id } = useParams<{ id: string }>();
  const [d, setD] = useState<any>(null);
  const [err, setErr] = useState("");
  const [imp, setImp] = useState<any>(null);

  const load = () =>
    api<any>(`/v1/platform/tenants/${id}/inspect/`).then(setD).catch((e) => setErr(e.message));
  useEffect(() => { if (id) load(); }, [id]);

  const patch = async (body: any) => {
    await api(`/v1/platform/tenants/${id}/`, { method: "PATCH", body: JSON.stringify(body) }).catch((ex) => setErr(ex.message));
    await load();
  };

  const impersonate = async () => {
    const r = await api<any>(`/v1/platform/tenants/${id}/impersonate/`, { method: "POST", body: "{}" })
      .catch((ex) => { setErr(ex.message); return null; });
    if (r) setImp(r);
  };

  if (err) return <div className="um-page"><div className="um-card" style={{ borderColor: "var(--um-danger)", color: "var(--um-danger)" }}>{err}</div></div>;
  if (!d) return <div className="um-page"><p className="um-sub">Loading connected dashboard…</p></div>;

  const t = d.tenant;
  const regRows = Object.entries(d.registers) as [string, any][];
  const totalRecords = regRows.reduce((a, [, rows]) => a + Object.values(rows).reduce((x: number, y: any) => x + (y as number), 0), 0);

  return (
    <div className="um-page">
      <div className="um-pagehead">
        <div>
          <h1 className="um-h1">
            <span style={{ color: STATUS_COLOR[t.status] ?? "inherit" }}>●</span> {t.name}
          </h1>
          <p className="um-sub">
            <code>{t.code}</code> · {t.plan} · {t.contact_email} · connected dashboard — you are looking inside this university
          </p>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <button className="um-btn um-btn-primary" onClick={impersonate}>Enter as admin</button>
          <Link className="um-btn" href="/platform/universities">← All universities</Link>
        </div>
      </div>

      {imp && (
        <div className="um-card" style={{ borderColor: "var(--um-accent)" }}>
          <h3 className="um-h3">Enter {t.name} as {imp.as_email}</h3>
          <p>You will operate inside this university with full admin powers (2h session, stamped as support access). Your owner session is replaced in this browser — log in as owner again to return.</p>
          <div style={{ display: "flex", gap: 8 }}>
            <button className="um-btn um-btn-primary" onClick={() => { backupOwnerTokens(); saveTokens(imp.access, imp.access); location.href = "/"; }}>
              Enter university
            </button>
            <button className="um-btn" onClick={() => setImp(null)}>Cancel</button>
          </div>
        </div>
      )}

      <div className="um-card">
        <h3 className="um-h3">Subscription controls</h3>
        <div style={{ display: "flex", gap: 12, flexWrap: "wrap", alignItems: "center" }}>
          <label>Status{" "}
            <select className="um-input" value={t.status} onChange={(e) => patch({ status: e.target.value })}>
              {["TRIAL", "ACTIVE", "SUSPENDED", "EXPIRED"].map((s) => <option key={s}>{s}</option>)}
            </select>
          </label>
          <label>Plan{" "}
            <select className="um-input" value={t.plan} onChange={(e) => patch({ plan: e.target.value })}>
              {["trial", "standard", "enterprise"].map((s) => <option key={s}>{s}</option>)}
            </select>
          </label>
          <label>Expires{" "}
            <input className="um-input" type="date" value={t.subscription_expires ?? ""}
              onChange={(e) => patch({ subscription_expires: e.target.value || null })} />
          </label>
          {t.status !== "SUSPENDED"
            ? <button className="um-btn" onClick={() => patch({ is_active: false })}>Suspend logins</button>
            : <button className="um-btn" onClick={() => patch({ is_active: true, status: "ACTIVE" })}>Reactivate</button>}
        </div>
      </div>

      <div className="um-statgrid">
        <div className="um-stat"><strong>{t.stats?.employees ?? 0}</strong><span>staff records</span></div>
        <div className="um-stat"><strong>{t.stats?.users ?? 0}</strong><span>user accounts</span></div>
        <div className="um-stat"><strong>{totalRecords}</strong><span>datapool rows</span></div>
        <div className="um-stat"><strong>{t.stats?.verified_records ?? 0}</strong><span>verified rows</span></div>
        <div className="um-stat"><strong>{d.pending_tasks}</strong><span>approvals waiting</span></div>
        <div className="um-stat"><strong>{d.sars}</strong><span>SAR records</span></div>
      </div>

      <div className="um-grid um-grid-2">
        <div className="um-card">
          <h3 className="um-h3">Datapool registers</h3>
          <table className="um-table">
            <thead><tr><th>Register</th><th>Status breakdown</th></tr></thead>
            <tbody>
              {regRows.map(([reg, rows]) => (
                <tr key={reg}>
                  <td>{reg}</td>
                  <td>{Object.entries(rows).length
                    ? Object.entries(rows).map(([s, n]) => `${s}: ${n}`).join(" · ")
                    : <span className="um-sub">empty</span>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="um-card">
          <h3 className="um-h3">Roles across the university</h3>
          <table className="um-table">
            <thead><tr><th>Role</th><th>Users</th></tr></thead>
            <tbody>
              {Object.entries(d.role_distribution).map(([r, n]) => (
                <tr key={r}><td>{r}</td><td>{String(n)}</td></tr>
              ))}
            </tbody>
          </table>

          <h3 className="um-h3" style={{ marginTop: 16 }}>Recent users</h3>
          <table className="um-table">
            <thead><tr><th>User</th><th>Last login</th></tr></thead>
            <tbody>
              {d.recent_users.map((u: any) => (
                <tr key={u.username}>
                  <td>{u.username}<br /><small>{u.email}</small></td>
                  <td>{u.last_login ? new Date(u.last_login).toLocaleString() : "never logged in"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
