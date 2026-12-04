"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { api } from "@/lib/api";

type Tenant = {
  id: string; name: string; code: string; status: string; plan: string;
  contact_email: string; created_at: string;
  stats?: { users: number; employees: number; records: number; verified_records: number };
};
type Quote = { id: string; university_name: string; status: string; created_at: string };

const STATUS_COLOR: Record<string, string> = {
  ACTIVE: "var(--um-ok)", TRIAL: "var(--um-accent)", SUSPENDED: "var(--um-danger)", EXPIRED: "var(--um-text-dim)",
};

export default function PlatformHome() {
  const [tenants, setTenants] = useState<Tenant[]>([]);
  const [quotes, setQuotes] = useState<Quote[]>([]);
  const [err, setErr] = useState("");

  useEffect(() => {
    api<{ results: Tenant[] }>("/v1/platform/tenants/").then((r) => setTenants(r.results)).catch((e) => setErr(e.message));
    api<{ results: Quote[] }>("/v1/platform/quotes/").then((r) => setQuotes(r.results)).catch(() => {});
  }, []);

  const tot = (k: "employees" | "users" | "records" | "verified_records") =>
    tenants.reduce((a, t) => a + (t.stats?.[k] ?? 0), 0);
  const newQuotes = quotes.filter((q) => q.status === "NEW").length;

  return (
    <div className="um-page">
      <div className="um-pagehead">
        <div>
          <h1 className="um-h1">Platform overview</h1>
          <p className="um-sub">The whole SaaS at a glance — health, growth, what needs your attention.</p>
        </div>
      </div>

      {err && <div className="um-card" style={{ borderColor: "var(--um-danger)", color: "var(--um-danger)" }}>{err}</div>}

      <div className="um-statgrid">
        <div className="um-stat"><strong>{tenants.length}</strong><span>universities onboard</span></div>
        <div className="um-stat"><strong>{tenants.filter((t) => t.status === "ACTIVE").length}</strong><span>active subscriptions</span></div>
        <div className="um-stat"><strong>{tot("employees")}</strong><span>staff records pooled</span></div>
        <div className="um-stat"><strong>{tot("records")}</strong><span>datapool rows</span></div>
        <div className="um-stat"><strong>{tot("verified_records")}</strong><span>verified rows</span></div>
        <div className="um-stat"><strong>{newQuotes}</strong><span>quotes awaiting you</span></div>
      </div>

      {newQuotes > 0 && (
        <div className="um-card" style={{ borderColor: "var(--um-accent)" }}>
          <strong>{newQuotes} new quote request{newQuotes > 1 ? "s" : ""}</strong> waiting in the pipeline.{" "}
          <Link href="/platform/quotes">Open pipeline →</Link>
        </div>
      )}

      <div className="um-card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <h3 className="um-h3">University health</h3>
          <Link className="um-btn" href="/platform/universities">Manage universities →</Link>
        </div>
        <table className="um-table">
          <thead>
            <tr><th>University</th><th>Status</th><th>Plan</th><th>Staff</th><th>Pool rows</th><th>Verified %</th><th></th></tr>
          </thead>
          <tbody>
            {tenants.map((t) => {
              const rec = t.stats?.records ?? 0;
              const ver = t.stats?.verified_records ?? 0;
              const pct = rec ? Math.round((ver / rec) * 100) : 0;
              return (
                <tr key={t.id}>
                  <td><strong>{t.name}</strong><br /><small><code>{t.code}</code></small></td>
                  <td><span style={{ color: STATUS_COLOR[t.status] ?? "inherit", fontWeight: 600 }}>●</span> {t.status}</td>
                  <td>{t.plan}</td>
                  <td>{t.stats?.employees ?? 0}</td>
                  <td>{rec}</td>
                  <td>
                    <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                      <div style={{ width: 70, height: 6, borderRadius: 3, background: "var(--um-border)" }}>
                        <div style={{ width: `${pct}%`, height: 6, borderRadius: 3, background: "var(--um-ok)" }} />
                      </div>
                      <small>{pct}%</small>
                    </div>
                  </td>
                  <td><Link className="um-btn" href={`/platform/universities/${t.id}`}>Open dashboard →</Link></td>
                </tr>
              );
            })}
            {!tenants.length && <tr><td colSpan={7}>No universities yet — provision the first from the Universities page.</td></tr>}
          </tbody>
        </table>
      </div>

      <div className="um-card">
        <h3 className="um-h3">Latest quote requests</h3>
        {quotes.length ? (
          <table className="um-table">
            <thead><tr><th>University</th><th>Status</th><th>Received</th></tr></thead>
            <tbody>
              {quotes.slice(0, 5).map((q) => (
                <tr key={q.id}>
                  <td>{q.university_name}</td>
                  <td>{q.status}</td>
                  <td><small>{new Date(q.created_at).toLocaleDateString()}</small></td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : <p className="um-sub">None yet — they arrive from the landing page form.</p>}
      </div>
    </div>
  );
}
