"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";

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

/** count-up animation — numbers sweep in like an instrument powering on */
function useCountUp(target: number, ms = 1100) {
  const [n, setN] = useState(0);
  const ref = useRef<number>(0);
  useEffect(() => {
    const start = performance.now();
    const tick = (t: number) => {
      const p = Math.min(1, (t - start) / ms);
      setN(Math.round(target * (1 - Math.pow(1 - p, 3))));
      if (p < 1) ref.current = requestAnimationFrame(tick);
    };
    ref.current = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(ref.current);
  }, [target, ms]);
  return n;
}

function Gadget({ label, value, sub, ok }: { label: string; value: number; sub: string; ok?: boolean }) {
  const n = useCountUp(value);
  return (
    <div className={`um-gadget${ok ? " um-g-ok" : ""}`}>
      <div className="um-orb">
        <span className="um-orb-ring" />
        <span className="um-orb-ring2" />
        <span className="um-orb-core">{n >= 1000 ? `${(n / 1000).toFixed(1)}k` : n}</span>
      </div>
      <div className="um-gadget-label">{label}</div>
      <div className="um-gadget-sub">{sub}</div>
    </div>
  );
}

function Ring({ pct, label, sub }: { pct: number; label: string; sub: string }) {
  const r = 52;
  const c = 2 * Math.PI * r;
  return (
    <div className="um-ring-wrap">
      <svg className="um-ring" width="130" height="130">
        <circle className="um-ring-bg" cx="65" cy="65" r={r} />
        <circle className="um-ring-fg" cx="65" cy="65" r={r}
          strokeDasharray={c} strokeDashoffset={c - (c * pct) / 100} />
        <text className="um-ring-center" x="65" y="-62" textAnchor="middle" transform="scale(1,-1)">{pct}%</text>
      </svg>
      <div>
        <div className="um-gadget-label">{label}</div>
        <div className="um-gadget-sub" style={{ maxWidth: 190 }}>{sub}</div>
      </div>
    </div>
  );
}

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
  const records = tot("records");
  const verified = tot("verified_records");
  const pct = records ? Math.round((verified / records) * 100) : 0;
  const active = tenants.filter((t) => t.status === "ACTIVE").length;

  return (
    <div className="um-page um-mc-scanline">
      <div className="um-pagehead">
        <div>
          <div className="um-mc-head">
            <span className="um-pulse" style={{ color: "var(--um-ok)", background: "var(--um-ok)" }} />
            <span className="um-gadget-label">mission control · live</span>
          </div>
          <h1 className="um-h1">Platform overview</h1>
          <p className="um-sub">Every university, every record, one instrument panel.</p>
        </div>
      </div>

      {err && <div className="um-card" style={{ borderColor: "var(--um-danger)", color: "var(--um-danger)" }}>{err}</div>}

      <div className="um-mc-grid">
        <Gadget label="Universities" value={tenants.length} sub={`${active} active subscription${active === 1 ? "" : "s"}`} />
        <Gadget label="Clients (users)" value={tot("users")} sub="accounts across all unis" ok />
        <Gadget label="Staff in pool" value={tot("employees")} sub="faculty & staff records" />
        <Gadget label="Datapool rows" value={records} sub="activity entries total" ok />
        <Gadget label="Verified rows" value={verified} sub="evidence-backed records" />
        <Gadget label="Quote alerts" value={newQuotes} sub="pipeline awaiting you" />
      </div>

      <div className="um-grid um-grid-2">
        <div className="um-card um-mc-scanline">
          <h3 className="um-h3">Datapool trust gauge</h3>
          <Ring pct={pct} label="verified / total records"
            sub="Share of datapool rows that passed office verification — the platform-wide data quality index." />
          <div style={{ marginTop: 14 }}>
            <Ring pct={tenants.length ? Math.round((active / Math.max(1, tenants.length)) * 100) : 0}
              label="subscription health" sub="Active universities as a share of all tenants onboard." />
          </div>
        </div>

        <div className="um-card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <h3 className="um-h3">Latest quote requests</h3>
            <Link className="um-btn" href="/platform/quotes">Pipeline →</Link>
          </div>
          {quotes.length ? (
            <table className="um-table">
              <tbody>
                {quotes.slice(0, 4).map((q) => (
                  <tr key={q.id}>
                    <td>{q.university_name}</td>
                    <td><span className="um-gadget-label">{q.status}</span></td>
                    <td><small>{new Date(q.created_at).toLocaleDateString()}</small></td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : <p className="um-sub">None yet — they arrive from the landing page form.</p>}
          {newQuotes > 0 && (
            <div className="um-card" style={{ borderColor: "var(--um-accent)", marginTop: 10 }}>
              <strong>{newQuotes} new quote request{newQuotes > 1 ? "s" : ""}</strong> need your attention.{" "}
              <Link href="/platform/quotes">Work the pipeline →</Link>
            </div>
          )}
        </div>
      </div>

      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", margin: "18px 0 10px" }}>
        <h3 className="um-h3" style={{ margin: 0 }}>University monitors</h3>
        <Link className="um-btn" href="/platform/universities">Manage universities →</Link>
      </div>

      <div className="um-monitor-grid">
        {tenants.map((t) => {
          const rec = t.stats?.records ?? 0;
          const ver = t.stats?.verified_records ?? 0;
          const vpct = rec ? Math.round((ver / rec) * 100) : 0;
          const users = t.stats?.users ?? 0;
          const emp = t.stats?.employees ?? 0;
          // mini bar visual: users, staff, rows, verified — proportions as signal bars
          const max = Math.max(1, users, emp, rec, ver);
          const bars = [users, emp, rec, ver].map((v) => Math.max(6, Math.round((v / max) * 100)));
          return (
            <div className="um-monitor" key={t.id}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <strong>
                  <span className="um-pulse" style={{ color: STATUS_COLOR[t.status], background: STATUS_COLOR[t.status] }} />
                  {t.name}
                </strong>
                <span className="um-gadget-label">{t.status}</span>
              </div>
              <div className="um-gadget-sub" style={{ marginTop: 4 }}>
                <code>{t.code}</code> · {t.plan} · {users} users · {emp} staff
              </div>
              <div className="um-monitor-bars" title="users · staff · rows · verified">
                {bars.map((h, i) => <span key={i} style={{ height: `${h}%` }} />)}
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: 10 }}>
                <span className="um-gadget-sub">{rec} rows · {vpct}% verified</span>
                <Link className="um-btn" href={`/platform/universities/${t.id}`}>Open →</Link>
              </div>
            </div>
          );
        })}
        {!tenants.length && (
          <div className="um-monitor">
            <p className="um-sub">No universities yet — provision the first from the Universities page.</p>
          </div>
        )}
      </div>
    </div>
  );
}
