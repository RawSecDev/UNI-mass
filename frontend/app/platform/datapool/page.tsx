"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { api } from "@/lib/api";

type Staff = {
  id: string; full_name: string; p_no: string; designation: string; department: string;
  email: string; tenant: string; tenant_code: string; records: number; verified: number;
};

export default function DataPoolPage() {
  const [rows, setRows] = useState<Staff[]>([]);
  const [tenants, setTenants] = useState<any[]>([]);
  const [tenant, setTenant] = useState("");
  const [q, setQ] = useState("");
  const [err, setErr] = useState("");

  const load = () => {
    const qs = new URLSearchParams();
    if (tenant) qs.set("tenant", tenant);
    if (q) qs.set("q", q);
    api<{ results: Staff[] }>(`/v1/platform/staff/?${qs}`).then((r) => setRows(r.results)).catch((e) => setErr(e.message));
  };
  useEffect(() => {
    api<{ results: any[] }>("/v1/platform/tenants/").then((r) => setTenants(r.results)).catch(() => {});
  }, []);
  useEffect(() => { load(); }, [tenant]);

  return (
    <div className="um-page">
      <div className="um-pagehead">
        <div>
          <h1 className="um-h1">Data Pool</h1>
          <p className="um-sub">Every staff record across every university — click through to the full verified record pool. This is what reports are generated from.</p>
        </div>
      </div>

      {err && <div className="um-card" style={{ borderColor: "var(--um-danger)", color: "var(--um-danger)" }}>{err}</div>}

      <div className="um-card">
        <div style={{ display: "flex", gap: 10, marginBottom: 14, flexWrap: "wrap" }}>
          <select className="um-input" style={{ maxWidth: 240 }} value={tenant} onChange={(e) => setTenant(e.target.value)}>
            <option value="">All universities</option>
            {tenants.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
          </select>
          <input className="um-input" style={{ maxWidth: 280 }} placeholder="Search name or P.No…"
            value={q} onChange={(e) => setQ(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && load()} />
          <button className="um-btn um-btn-primary" onClick={load}>Search</button>
          <span className="um-sub" style={{ alignSelf: "center" }}>{rows.length} staff</span>
        </div>

        <table className="um-table">
          <thead>
            <tr><th>Staff member</th><th>P.No</th><th>Designation</th><th>Department</th><th>University</th><th>Pool rows</th><th>Verified</th><th></th></tr>
          </thead>
          <tbody>
            {rows.map((s) => (
              <tr key={s.id}>
                <td><strong>{s.full_name}</strong><br /><small>{s.email}</small></td>
                <td><code>{s.p_no}</code></td>
                <td>{s.designation}</td>
                <td>{s.department || "—"}</td>
                <td>{s.tenant}<br /><small><code>{s.tenant_code}</code></small></td>
                <td>{s.records}</td>
                <td style={{ color: s.verified ? "var(--um-ok)" : "inherit" }}>{s.verified}</td>
                <td><Link className="um-btn" href={`/platform/datapool/${s.id}`}>Open pool →</Link></td>
              </tr>
            ))}
            {!rows.length && <tr><td colSpan={8}>No staff records in the pool yet.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
