"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { Hero, Kpi, Panel, StatusPill } from "@/components/bits";
import { Topbar } from "@/components/topbar";
import { api } from "@/lib/api";

const SAR_CATEGORIES = [
  { key: "A", name: "Academics (teaching & supervision)", max: 40, claimed: 27.5, verified: 24.0 },
  { key: "B", name: "Research & consultancy", max: 15, claimed: 9.0, verified: 7.0 },
  { key: "C", name: "Technology / patents", max: 7, claimed: 2.0, verified: 2.0 },
  { key: "D", name: "Publications", max: 13, claimed: 11.0, verified: 8.0 },
  { key: "E", name: "Outreach / capacity building", max: 5, claimed: 3.0, verified: 3.0 },
  { key: "F", name: "Services to university", max: 10, claimed: 6.0, verified: 6.0 },
  { key: "G", name: "Pen picture (authority-written)", max: 10, claimed: null, verified: null },
];

export default function Dashboard() {
  const [me, setMe] = useState<any>(null);
  const [employee, setEmployee] = useState<any>(null);
  const [sars, setSars] = useState<any[]>([]);
  const [inbox, setInbox] = useState<any[]>([]);

  useEffect(() => {
    api<any>("/v1/accounts/me/").then(setMe).catch(() => {});
    api<any>("/v1/people/employees/me/").then(setEmployee).catch(() => {});
    api<any>("/v1/sar/sars/").then((d) => setSars(d.results ?? [])).catch(() => {});
    api<any>("/v1/workflow/inbox/?page_size=8").then((d) => setInbox(d.results ?? [])).catch(() => {});
  }, []);

  const claimed = SAR_CATEGORIES.reduce((s, c) => s + (c.claimed ?? 0), 0);
  const verified = SAR_CATEGORIES.reduce((s, c) => s + (c.verified ?? 0), 0);

  return (
    <>
      <Topbar />
      <Hero
        eyebrow="SAR 2026 cycle · open until 10 Jan"
        title={<>Paperless appraisal,<br />end to end.</>}
        lede={
          me ? (
            <>
              <strong>{me.first_name || me.email}</strong>
              {employee && (
                <>
                  {" — "}
                  {employee.designation?.replace(/_/g, " ")}
                  <br />
                  {employee.org_unit_name} · {employee.faculty_name} · Service {employee.length_of_service}
                </>
              )}
            </>
          ) : (
            "Profile, activities and evidence entered once — every form prefilled, every approval routed."
          )
        }
        actions={
          <>
            <Link className="uaf-button uaf-button-primary" href="/sar">Continue SAR 2026</Link>
            <Link className="uaf-button uaf-button-secondary" href="/pending">My Pending</Link>
          </>
        }
      />

      <section className="uaf-section">
        <div className="uaf-grid uaf-grid-4">
          <Kpi label="Pending on my desk" value={inbox.length} detail="Items awaiting your action." />
          <Kpi label="SAR 2026 status" value={<StatusPill status={sars[0]?.status || "DRAFT"} />} detail="Current appraisal state." />
          <Kpi label="Claimed / Verified" value={`${claimed} / ${verified}`} detail="SAR marks so far (of 100)." />
          <Kpi label="Profile" value={employee ? "92%" : "—"} detail="Completion — bio, quals, bank." />
        </div>
      </section>

      <section className="uaf-section">
        <div className="uaf-section-header">
          <div>
            <h2>My Pending</h2>
            <p className="uaf-section-note">Items waiting on your desk, oldest first.</p>
          </div>
          <Link className="uaf-button uaf-button-secondary uaf-btn--compact" href="/pending">Open inbox</Link>
        </div>
        <Panel title="Approval queue" badge={<span className="uaf-status">authority scope</span>}>
          <div className="uaf-table-wrap">
            <table className="uaf-table">
              <thead>
                <tr><th>Item</th><th>Stage</th><th>Type</th><th>Due</th><th>Status</th><th></th></tr>
              </thead>
              <tbody>
                {inbox.map((t: any) => (
                  <tr key={t.id}>
                    <td className="uaf-mono">{t.subject}</td>
                    <td>{t.stage_label}</td>
                    <td>{t.doc_type}</td>
                    <td className="uaf-muted">{t.due_at || "—"}</td>
                    <td><StatusPill status={t.status} /></td>
                    <td><Link className="uaf-button uaf-button-accent uaf-btn--compact" href="/pending">Act</Link></td>
                  </tr>
                ))}
                {inbox.length === 0 && (
                  <tr><td colSpan={6} className="uaf-muted">Nothing pending — your desk is clear.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </Panel>
      </section>

      <section className="uaf-section">
        <div className="uaf-section-header">
          <div>
            <h2>SAR 2026 — category scores</h2>
            <p className="uaf-section-note">Claimed vs Dean-verified marks, per category (max 100).</p>
          </div>
        </div>
        <div className="uaf-grid uaf-grid-2">
          <Panel title="Score breakdown" badge={<span className="uaf-badge">{Math.round(verified)} / 100</span>} padded>
            {SAR_CATEGORIES.map((c) => (
              <div key={c.key} style={{ marginBottom: 14 }}>
                <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
                  <span style={{ fontWeight: 550 }}>
                    <span className="uaf-mono" style={{ marginRight: 8 }}>{c.key}</span>
                    {c.name}
                  </span>
                  <span className="uaf-muted uaf-mono" style={{ fontSize: 12 }}>
                    {c.claimed ?? "—"} / {c.verified ?? "—"} of {c.max}
                  </span>
                </div>
                <div className="uaf-progress" title={`${c.claimed ?? 0} of ${c.max}`}>
                  <span style={{ width: `${(((c.claimed ?? 0) / c.max) * 100).toFixed(0)}%` }} />
                </div>
              </div>
            ))}
            <div style={{ display: "flex", justifyContent: "space-between", borderTop: "1px solid var(--uaf-gray-400)", paddingTop: 12, fontWeight: 650 }}>
              <span>Grand total</span>
              <span className="uaf-mono">{claimed} / {verified} of 100</span>
            </div>
          </Panel>

          <Panel title="Recent SARs" badge={<span className="uaf-status">faculty scope</span>}>
            <div className="uaf-table-wrap">
              <table className="uaf-table">
                <thead>
                  <tr><th>Cycle</th><th>Status</th><th>Total</th><th>Grade</th><th>Version</th></tr>
                </thead>
                <tbody>
                  {sars.map((s) => (
                    <tr key={s.id}>
                      <td>{s.cycle_name}</td>
                      <td><StatusPill status={s.status} /></td>
                      <td className="uaf-mono">{s.total_verified ?? s.total_claimed ?? "—"}</td>
                      <td>{s.grade_label || "—"}</td>
                      <td className="uaf-mono">v{s.version}</td>
                    </tr>
                  ))}
                  {sars.length === 0 && (
                    <tr><td colSpan={5} className="uaf-muted">No SAR records yet.</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </Panel>
        </div>
      </section>

      <footer className="uaf-footer">
        <span>UNI-MASS — University Management, Appraisal &amp; Services Suite</span>
        <span className="uaf-footer-links">
          <Link href="/sar">SAR</Link>
          <Link href="/oric">ORIC</Link>
          <Link href="/admin">Admin</Link>
        </span>
      </footer>
    </>
  );
}
