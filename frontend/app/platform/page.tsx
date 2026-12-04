"use client";

import { useEffect, useState } from "react";

import { api } from "@/lib/api";

type Tenant = {
  id: string;
  name: string;
  code: string;
  status: string;
  plan: string;
  contact_email: string;
  subscription_expires: string | null;
  created_at: string;
  stats?: { users: number; employees: number; records: number; verified_records: number };
};

export default function PlatformPage() {
  const [tenants, setTenants] = useState<Tenant[]>([]);
  const [err, setErr] = useState("");
  const [form, setForm] = useState({ name: "", code: "", admin_email: "", admin_name: "", plan: "trial" });
  const [cred, setCred] = useState<any>(null);
  const [busy, setBusy] = useState(false);

  const load = () =>
    api<{ results: Tenant[] }>("/v1/platform/tenants/")
      .then((r) => setTenants(r.results))
      .catch((e) => setErr(e.message || "Platform owner access only."));

  useEffect(() => { load(); }, []);

  const create = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setErr("");
    try {
      const t = await api<any>("/v1/platform/tenants/", { method: "POST", body: JSON.stringify(form) });
      setCred(t.admin_credentials);
      setForm({ name: "", code: "", admin_email: "", admin_name: "", plan: "trial" });
      await load();
    } catch (ex: any) {
      setErr(ex.message);
    } finally {
      setBusy(false);
    }
  };

  const patch = async (id: string, body: any) => {
    await api(`/v1/platform/tenants/${id}/`, { method: "PATCH", body: JSON.stringify(body) }).catch((ex) => setErr(ex.message));
    await load();
  };

  const inp = (k: keyof typeof form, ph: string, type = "text") => (
    <input className="um-input" type={type} placeholder={ph} value={form[k]}
      onChange={(e) => setForm({ ...form, [k]: e.target.value })} required={k !== "admin_name"} />
  );

  return (
    <div className="um-page">
      <div className="um-pagehead">
        <div>
          <h1 className="um-h1">Platform — Universities</h1>
          <p className="um-sub">Every tenant-university on the datapool: provision, monitor, manage subscriptions.</p>
        </div>
      </div>

      {err && <div className="um-card" style={{ borderColor: "var(--um-danger)", color: "var(--um-danger)" }}>{err}</div>}

      {cred && (
        <div className="um-card" style={{ borderColor: "var(--um-ok)" }}>
          <h3 className="um-h3">University provisioned — first admin credentials (shown once)</h3>
          <p>Username: <code>{cred.username}</code> · Email: <code>{cred.email}</code> · Password: <code>{cred.password}</code></p>
          <button className="um-btn" onClick={() => setCred(null)}>I have saved these — dismiss</button>
        </div>
      )}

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
            <tr>
              <th>University</th><th>Code</th><th>Status</th><th>Plan</th>
              <th>Staff</th><th>Users</th><th>Records</th><th>Verified</th><th></th>
            </tr>
          </thead>
          <tbody>
            {tenants.map((t) => (
              <tr key={t.id}>
                <td><strong>{t.name}</strong><br /><small>{t.contact_email}</small></td>
                <td><code>{t.code}</code></td>
                <td>
                  <select className="um-input" value={t.status}
                    onChange={(e) => patch(t.id, { status: e.target.value })}>
                    {["TRIAL", "ACTIVE", "SUSPENDED", "EXPIRED"].map((s) => <option key={s}>{s}</option>)}
                  </select>
                </td>
                <td>{t.plan}</td>
                <td>{t.stats?.employees ?? "—"}</td>
                <td>{t.stats?.users ?? "—"}</td>
                <td>{t.stats?.records ?? "—"}</td>
                <td>{t.stats?.verified_records ?? "—"}</td>
                <td>
                  <button className="um-btn" onClick={() => patch(t.id, { is_active: false })}
                    title="Block tenant logins">Suspend</button>
                </td>
              </tr>
            ))}
            {!tenants.length && !err && <tr><td colSpan={9}>No universities yet — provision the first above.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
