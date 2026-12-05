"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { Hero, Kpi, Panel, StatusPill } from "@/components/bits";
import { api, downloadApi } from "@/lib/api";

const AUTHORITY_ROLES = ["HOD", "PRINCIPAL", "DEAN", "VC"];
const ADMIN_ROLES = ["ADMIN", "REGISTRAR", "AUDITOR"];

const REGISTER_LABELS: Record<string, string> = {
  publication: "Publications", researchgrant: "Research grants", project: "Projects",
  patent: "Patents & IP", startup: "Startups", award: "Awards",
  supervision: "Supervision", outreachactivity: "Outreach",
  consultancyagreement: "Consultancy", technology: "Technology transfer",
  industrylinkage: "Industry linkages", inventiondisclosure: "Disclosures",
  coursefile: "Course files", courseclo: "CLO/PLO attainment",
};

const SAR_ENABLED = process.env.NEXT_PUBLIC_ENABLE_SAR === "1";

export default function Dashboard() {
  const [me, setMe] = useState<any>(null);
  const [employee, setEmployee] = useState<any>(null);
  const [d, setD] = useState<any>(null);

  useEffect(() => {
    let cancelled = false;
    api<any>("/v1/accounts/me").then((u) => {
      if (cancelled) return;
      setMe(u);
      // the platform owner is tenant-less: the faculty dashboard is meaningless
      // (and would aggregate across tenants) — their home is the console
      const rs = (u?.roles ?? []).map((r: any) => r.role ?? r);
      if (rs.includes("PLATFORM_ADMIN")) {
        location.replace("/platform");
        return;
      }
      api<any>("/v1/people/employees/me").then((e) => { if (!cancelled) setEmployee(e); }).catch(() => {});
      api<any>("/v1/dashboard").then((x) => { if (!cancelled) setD(x); }).catch(() => {});
    }).catch(() => {});
    return () => { cancelled = true; };
  }, []);

  const roles: string[] = d?.roles ?? [];
  const isAuthority = roles.some((r) => AUTHORITY_ROLES.includes(r));
  const isOric = roles.includes("ORIC") || roles.includes("ADMIN");
  const isAdmin = me?.roles?.some((r: any) => ADMIN_ROLES.includes(r.role));
  const isFaculty = d?.has_employee;
  const sar = d?.latest_sar;
  const breakdown = sar?.breakdown;
  const sectionOrder = new Map<string, number>(
    (sar?.template?.sections ?? []).map((s: any) => [s.key as string, Number(s.order ?? 0)])
  );
  const sectionKeys = Object.keys(breakdown?.sections ?? {})
    .sort((a, b) => (sectionOrder.get(a) ?? 99) - (sectionOrder.get(b) ?? 99) || a.localeCompare(b));
  const verifiedGrand = sectionKeys.reduce((t, k) => {
    const sec = breakdown.sections[k];
    const v = Object.entries(breakdown.params ?? {})
      .filter(([, p]: any) => p.section === k)
      .reduce((s: number, [, p]: any) => s + (p.verified ?? p.claimed ?? 0), 0);
    return t + Math.min(v, sec?.max ?? 0);
  }, 0);
  const claimed = breakdown?.grand ?? 0;

  const claimedOric = Object.values(d?.oric_counts ?? {}).reduce(
    (t: number, c: any) => t + (c.CLAIMED ?? 0), 0
  );
  const poolTotal = Object.values(d?.oric_counts ?? {}).reduce(
    (t: number, c: any) => t + Object.values(c).reduce((x: number, n) => x + Number(n || 0), 0), 0
  );
  const poolVerified = Object.values(d?.oric_counts ?? {}).reduce(
    (t: number, c: any) => t + (c.VERIFIED ?? 0), 0
  );
  const verificationRate = poolTotal ? Math.round((poolVerified / poolTotal) * 100) : 0;

  return (
    <>
      <Hero
        eyebrow={d?.cycle ? `${d.cycle.name} · open` : "UNI-MASS"}
        title={<>One faculty datapool,<br />every report.</>}
        lede={
          me ? (
            <>
              <strong>{me.first_name || me.email}</strong>
              {employee && (
                <>
                  {" — "}{employee.designation?.replace(/_/g, " ")}
                  <br />
                  {employee.org_unit_name} · {employee.faculty_name} · Service {employee.length_of_service}
                </>
              )}
              {d?.posts?.length > 0 && (
                <>
                  <br />
                  <span className="um-status um-status-verified">
                    {d.posts.map((p: any) => p.title).join(" · ")}
                  </span>
                </>
              )}
            </>
          ) : "Enter teaching, research, service and evidence once — verification health is visible here, and institutional reports become exports instead of spreadsheets."
        }
        actions={
          <>
            {SAR_ENABLED && isFaculty && <Link className="um-button um-button-primary" href="/sar">Continue SAR</Link>}
            {isFaculty && (["academic", "compact", "dossier"] as const).map((fmt) => (
              <button key={fmt} className="um-button um-button-secondary"
                onClick={() => downloadApi(`/v1/people/employees/me/cv?cv_format=${fmt}`, `faculty-cv-${fmt}.pdf`)}>
                {fmt === "academic" ? "Full CV" : fmt === "compact" ? "Compact CV" : "Dossier CV"}
              </button>
            ))}
            <Link className="um-button um-button-secondary" href="/pending">My Pending</Link>
          </>
        }
      />

      <section className="um-section">
        <div className="um-grid um-grid-4">
          <Kpi label="Pending on my desk" value={d?.pending_count ?? "—"} detail="Items awaiting your action." />
          <Kpi label="Datapool records" value={poolTotal} detail="Activity rows in your scope." />
          <Kpi label="Verified records" value={`${poolVerified} · ${verificationRate}%`} detail="Ready to feed institutional reports." />
          <Kpi label="Awaiting verification" value={claimedOric} detail="Claimed activity records." />
        </div>
      </section>

      {d?.duplicate_warnings?.length > 0 && (
        <section className="um-section">
          <div className="um-card" style={{ borderColor: "var(--um-danger)" }}>
            <h3 style={{ marginTop: 0 }}>Duplicate warnings</h3>
            <p className="um-sub">These records share identifiers that should normally be unique. Resolve them before verification/report generation.</p>
            <ul style={{ marginBottom: 0 }}>
              {d.duplicate_warnings.map((w: any, i: number) => <li key={i}>{w.message}</li>)}
            </ul>
          </div>
        </section>
      )}

      {/* ---------- AUTHORITY DESK ---------- */}
      {isAuthority && (
        <section className="um-section">
          <div className="um-section-header">
            <div>
              <h2>Authority desk</h2>
              <p className="um-section-note">
                {d?.posts?.map((p: any) => `${p.title} — ${p.org_unit}`).join(" · ") || "SARs routed to you."}
              </p>
            </div>
            <Link className="um-button um-button-secondary um-btn--compact" href="/pending">Open inbox</Link>
          </div>
          <Panel title="SARs awaiting my action" badge={<span className="um-status">{d?.desk_sars?.length ?? 0} on desk</span>}>
            <div className="um-table-wrap">
              <table className="um-table">
                <thead>
                  <tr><th>Faculty</th><th>P.No</th><th>Status</th><th>Claimed</th><th>My stage</th><th></th></tr>
                </thead>
                <tbody>
                  {(d?.inbox ?? []).map((t: any) => (
                    <tr key={t.id}>
                      <td>{t.subject_employee?.name ?? "—"}</td>
                      <td className="um-mono">{t.subject_employee?.p_no ?? "—"}</td>
                      <td><StatusPill status={t.doc_type} /></td>
                      <td className="um-muted um-mono">{t.subject?.split("·").pop()?.trim()}</td>
                      <td>{t.stage_label}</td>
                      <td><Link className="um-button um-button-accent um-btn--compact" href={`/sar?id=${t.subject_id}`}>Review</Link></td>
                    </tr>
                  ))}
                  {(d?.inbox ?? []).length === 0 && (
                    <tr><td colSpan={6} className="um-muted">Nothing routed to you right now.</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </Panel>
        </section>
      )}

      {/* ---------- ORIC VERIFICATION DESK ---------- */}
      {isOric && (
        <section className="um-section">
          <div className="um-section-header">
            <div>
              <h2>ORIC verification queue</h2>
              <p className="um-section-note">Claimed records waiting for office verification, per register.</p>
            </div>
            <Link className="um-button um-button-secondary um-btn--compact" href="/oric">Open registers</Link>
          </div>
          <div className="um-grid um-grid-4">
            {Object.entries(REGISTER_LABELS).map(([key, label]) => {
              const c = (d?.oric_counts ?? {})[key] ?? {};
              return (
                <div className="um-card" key={key}>
                  <span className="um-card-label">{label}</span>
                  <span className="um-card-detail">
                    <strong className="um-mono" style={{ fontSize: 20 }}>{c.CLAIMED ?? 0}</strong> claimed ·{" "}
                    <span className="um-muted">{c.VERIFIED ?? 0} verified · {c.DRAFT ?? 0} drafts</span>
                  </span>
                </div>
              );
            })}
          </div>
        </section>
      )}

      {/* ---------- SAR PIPELINE (authority + admin) ---------- */}
      {SAR_ENABLED && d?.sar_status_counts && (
        <section className="um-section">
          <div className="um-section-header">
            <div>
              <h2>SAR pipeline</h2>
              <p className="um-section-note">Status of all SARs in your scope this cycle.</p>
            </div>
          </div>
          <div className="um-grid um-grid-4">
            {["DRAFT", "SUBMITTED", "HOD_REVIEW", "DEAN_REVIEW", "VC_REVIEW", "LOCKED", "RETURNED"].map((s) => (
              <Kpi key={s} label={s.replace("_", " ").toLowerCase()} value={d.sar_status_counts[s] ?? 0} detail="SARs" />
            ))}
          </div>
        </section>
      )}

      {/* ---------- MY PENDING (everyone) ---------- */}
      {!isAuthority && (
        <section className="um-section">
          <div className="um-section-header">
            <div>
              <h2>My Pending</h2>
              <p className="um-section-note">Items waiting on your desk, oldest first.</p>
            </div>
            <Link className="um-button um-button-secondary um-btn--compact" href="/pending">Open inbox</Link>
          </div>
          <Panel title="Approval queue" badge={<span className="um-status">authority scope</span>}>
            <div className="um-table-wrap">
              <table className="um-table">
                <thead>
                  <tr><th>Item</th><th>Stage</th><th>Type</th><th>Due</th><th>Status</th><th></th></tr>
                </thead>
                <tbody>
                  {(d?.inbox ?? []).map((t: any) => (
                    <tr key={t.id}>
                      <td className="um-mono">{t.subject_employee?.name ?? t.subject}</td>
                      <td>{t.stage_label}</td>
                      <td>{t.doc_type}</td>
                      <td className="um-muted">{t.due_at || "—"}</td>
                      <td><StatusPill status={t.status} /></td>
                      <td><Link className="um-button um-button-accent um-btn--compact" href="/pending">Act</Link></td>
                    </tr>
                  ))}
                  {(d?.inbox ?? []).length === 0 && (
                    <tr><td colSpan={6} className="um-muted">Nothing pending — your desk is clear.</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </Panel>
        </section>
      )}

      {/* ---------- FACULTY SAR ---------- */}
      {SAR_ENABLED && isFaculty && sar && (
        <section className="um-section">
          <div className="um-section-header">
            <div>
              <h2>My SAR — {sar.cycle_name}</h2>
              <p className="um-section-note">Claimed vs verified marks per category (max 100).</p>
            </div>
            {SAR_ENABLED && <Link className="um-button um-button-secondary um-btn--compact" href="/sar">Open SAR</Link>}
          </div>
          <div className="um-grid um-grid-2">
            <Panel title="Score breakdown" badge={<span className="um-badge">{verifiedGrand.toFixed(0)} / 100 verified</span>} padded>
              {sectionKeys.map((k) => {
                const sec = breakdown.sections[k];
                const secVerified = Object.entries(breakdown.params ?? {})
                  .filter(([, p]: any) => p.section === k)
                  .reduce((s: number, [, p]: any) => s + (p.verified ?? p.claimed ?? 0), 0);
                return (
                  <div key={k} style={{ marginBottom: 14 }}>
                    <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
                      <span style={{ fontWeight: 550 }}>
                        <span className="um-mono" style={{ marginRight: 8 }}>{k}</span>
                        {sar.template.sections.find((s: any) => s.key === k)?.title ?? ""}
                      </span>
                      <span className="um-muted um-mono" style={{ fontSize: 12 }}>
                        {sec.claimed?.toFixed(1)} / {Math.min(secVerified, sec.max).toFixed(1)} of {sec.max}
                      </span>
                    </div>
                    <div className="um-progress">
                      <span style={{ width: `${((sec.claimed / (sec.max || 1)) * 100).toFixed(0)}%` }} />
                    </div>
                  </div>
                );
              })}
              <div style={{ display: "flex", justifyContent: "space-between", borderTop: "1px solid var(--um-gray-400)", paddingTop: 12, fontWeight: 650 }}>
                <span>Grand total</span>
                <span className="um-mono">{claimed.toFixed(1)} / {verifiedGrand.toFixed(1)} of 100</span>
              </div>
            </Panel>
            <Panel title="Outcome" badge={<StatusPill status={sar.status} />}>
              <div className="um-table-wrap">
                <table className="um-table">
                  <tbody>
                    <tr><td>Grade</td><td><strong>{sar.grade_label || "—"}</strong></td></tr>
                    <tr><td>Increment eligible</td><td>{sar.increment_eligible === null ? "—" : sar.increment_eligible ? "Yes" : "No"}</td></tr>
                    <tr><td>Appreciation letter</td><td>{sar.appreciation_letter ? "Yes" : "—"}</td></tr>
                    <tr><td>Extra increment</td><td>{sar.extra_increment ? "Yes" : "—"}</td></tr>
                    <tr><td>Submitted</td><td className="um-muted">{sar.submitted_at?.slice(0, 10) ?? "not yet"}</td></tr>
                  </tbody>
                </table>
              </div>
            </Panel>
          </div>
        </section>
      )}

      <footer className="um-footer">
        <span>UNI-MASS — University Management, Appraisal &amp; Services Suite</span>
        <span className="um-footer-links">
          <Link href="/oric">ORIC</Link>
          <Link href="/admin">Admin</Link>
        </span>
      </footer>
    </>
  );
}
