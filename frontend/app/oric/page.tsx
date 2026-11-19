"use client";

import { useEffect, useMemo, useState } from "react";

import { Hero, Kpi, Panel, StatusPill } from "@/components/bits";
import { Topbar } from "@/components/topbar";
import { api } from "@/lib/api";

type Field = { name: string; label: string; type: "text" | "number" | "bool" | "select"; options?: [string, string][] };
type Register = { key: string; model: string; label: string; fields: Field[]; columns: string[] };

const REGISTERS: Register[] = [
  { key: "publications", model: "publication", label: "Publications", columns: ["title", "journal", "year", "impact_factor", "status"],
    fields: [
      { name: "title", label: "Title", type: "text" },
      { name: "journal", label: "Journal", type: "text" },
      { name: "year", label: "Year", type: "number" },
      { name: "impact_factor", label: "Impact factor", type: "number" },
      { name: "hec_recognized", label: "HEC recognized (no IF)", type: "bool" },
      { name: "author_position", label: "Author position", type: "select", options: [["first", "First"], ["second", "Second"], ["corresponding", "Corresponding"], ["co", "Co-author"]] },
    ] },
  { key: "grants", model: "researchgrant", label: "Research grants", columns: ["title", "funding_agency", "amount_million", "role", "year", "status"],
    fields: [
      { name: "title", label: "Title", type: "text" },
      { name: "funding_agency", label: "Funding agency", type: "text" },
      { name: "amount_million", label: "Amount (million Rs)", type: "number" },
      { name: "role", label: "Role", type: "select", options: [["PI", "PI"], ["CO_PI", "Co-PI"]] },
      { name: "status_year", label: "Status", type: "select", options: [["EARNED", "Earned"], ["ONGOING", "Ongoing"], ["COMPLETED", "Completed"]] },
      { name: "year", label: "Year", type: "number" },
    ] },
  { key: "projects", model: "project", label: "Projects", columns: ["title", "funding_agency", "year", "status"],
    fields: [
      { name: "title", label: "Title", type: "text" },
      { name: "funding_agency", label: "Funding agency", type: "text" },
      { name: "oric_screened", label: "ORIC screened", type: "bool" },
      { name: "submitted_to_funder", label: "Submitted to funder", type: "bool" },
      { name: "year", label: "Year", type: "number" },
    ] },
  { key: "patents", model: "patent", label: "Patents & IP", columns: ["title", "kind", "certified", "year", "status"],
    fields: [
      { name: "title", label: "Title", type: "text" },
      { name: "kind", label: "Kind", type: "text" },
      { name: "certified", label: "Certified (vs submitted)", type: "bool" },
      { name: "is_main_filer", label: "Main filer", type: "bool" },
      { name: "year", label: "Year", type: "number" },
    ] },
  { key: "startups", model: "startup", label: "Startups", columns: ["name", "incubator", "role", "turnover_million", "year", "status"],
    fields: [
      { name: "name", label: "Name", type: "text" },
      { name: "incubator", label: "Incubator", type: "select", options: [["BIC", "BIC"], ["NIC", "NIC"]] },
      { name: "role", label: "Role", type: "select", options: [["FOUNDER", "Founder"], ["CO_FOUNDER", "Co-founder"], ["SUPERVISOR", "Supervisor"]] },
      { name: "turnover_million", label: "Turnover (M Rs)", type: "number" },
      { name: "year", label: "Year", type: "number" },
    ] },
  { key: "awards", model: "award", label: "Awards", columns: ["title", "level", "body", "year", "status"],
    fields: [
      { name: "title", label: "Title", type: "text" },
      { name: "level", label: "Level", type: "select", options: [["INTERNATIONAL", "International"], ["NATIONAL", "National"]] },
      { name: "body", label: "Awarding body", type: "text" },
      { name: "year", label: "Year", type: "number" },
    ] },
  { key: "supervisions", model: "supervision", label: "Supervision", columns: ["student_name", "level", "role", "produced", "year", "status"],
    fields: [
      { name: "student_name", label: "Student", type: "text" },
      { name: "level", label: "Level", type: "select", options: [["PHD", "PhD"], ["MS", "MS"], ["FYP", "FYP"], ["SEMINAR", "Seminar"]] },
      { name: "role", label: "Role", type: "select", options: [["SUPERVISOR", "Supervisor"], ["CO_SUPERVISOR", "Co-supervisor"], ["MEMBER", "Member"]] },
      { name: "produced", label: "Produced (vs ongoing)", type: "bool" },
      { name: "student_published_article", label: "Student published article", type: "bool" },
      { name: "year", label: "Year", type: "number" },
    ] },
  { key: "outreach", model: "outreachactivity", label: "Outreach", columns: ["title", "kind", "international", "days", "status"],
    fields: [
      { name: "title", label: "Title", type: "text" },
      { name: "kind", label: "Kind", type: "text" },
      { name: "international", label: "International", type: "bool" },
      { name: "days", label: "Days", type: "number" },
      { name: "role", label: "Role", type: "text" },
    ] },
  { key: "consultancies", model: "consultancyagreement", label: "Consultancy", columns: ["title", "party", "amount_million", "year", "status"],
    fields: [
      { name: "title", label: "Title", type: "text" },
      { name: "party", label: "Party", type: "text" },
      { name: "amount_million", label: "Amount (M Rs)", type: "number" },
      { name: "year", label: "Year", type: "number" },
    ] },
  { key: "technologies", model: "technology", label: "Technology", columns: ["title", "kind", "year", "status"],
    fields: [
      { name: "title", label: "Title", type: "text" },
      { name: "kind", label: "Kind", type: "text" },
      { name: "year", label: "Year", type: "number" },
    ] },
  { key: "linkages", model: "industrylinkage", label: "Industry linkages", columns: ["party", "kind", "international", "year", "status"],
    fields: [
      { name: "party", label: "Party", type: "text" },
      { name: "kind", label: "Kind", type: "select", options: [["MOU", "MoU"], ["LOI", "LoI"]] },
      { name: "international", label: "International", type: "bool" },
      { name: "year", label: "Year", type: "number" },
    ] },
  { key: "disclosures", model: "inventiondisclosure", label: "Disclosures", columns: ["title", "year", "status"],
    fields: [
      { name: "title", label: "Title", type: "text" },
      { name: "year", label: "Year", type: "number" },
    ] },
];

export default function Oric() {
  const [reg, setReg] = useState(REGISTERS[0]);
  const [rows, setRows] = useState<any[]>([]);
  const [counts, setCounts] = useState<Record<string, number>>({});
  const [form, setForm] = useState<Record<string, any>>({});
  const [showForm, setShowForm] = useState(false);
  const [officer, setOfficer] = useState(false);
  const [msg, setMsg] = useState("");

  const load = () =>
    api<any>(`/v1/oric/${reg.key}?page_size=100`)
      .then((d) => setRows(d.results ?? []))
      .catch(() => setRows([]));

  useEffect(() => {
    api<any>("/v1/dashboard").then((d) => {
      setOfficer(d.roles?.includes("ORIC") || d.roles?.includes("ADMIN"));
      setCounts(
        Object.fromEntries(
          Object.entries(d.oric_counts ?? {}).map(([k, v]: any) => [k, v.CLAIMED ?? 0])
        )
      );
    }).catch(() => {});
  }, []);
  useEffect(() => { setShowForm(false); setForm({}); setMsg(""); load(); },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [reg]);

  const tallies = useMemo(() => {
    const t = { DRAFT: 0, CLAIMED: 0, VERIFIED: 0, REJECTED: 0 };
    rows.forEach((r) => { t[r.status as keyof typeof t] = (t[r.status as keyof typeof t] ?? 0) + 1; });
    return t;
  }, [rows]);

  async function create() {
    try {
      await api(`/v1/oric/${reg.key}`, { method: "POST", body: JSON.stringify(form) });
      setShowForm(false); setForm({}); setMsg("Saved as draft — submit when ready.");
      await load();
    } catch (e: any) { setMsg(e.message); }
  }

  async function call(id: string, action: string, body: any = {}) {
    try {
      await api(`/v1/oric/${reg.key}/${id}/${action}`, { method: "POST", body: JSON.stringify(body) });
      await load();
    } catch (e: any) { alert(e.message); }
  }

  const cell = (r: any, col: string) => {
    const v = r[col];
    if (v === true) return "Yes";
    if (v === false) return "No";
    if (v === null || v === undefined || v === "") return "—";
    return String(v);
  };

  return (
    <>
      <Topbar />
      <Hero
        compact
        eyebrow="ORIC — year-round capture"
        title="Research activity, appraisal-ready."
        lede="Record once, verify once. Only verified activity feeds your SAR and KPI dashboards."
      />
      <section className="uaf-section">
        <div className="uaf-grid uaf-grid-4">
          <Kpi label="Verified" value={tallies.VERIFIED} detail="Feeds SAR automatically." />
          <Kpi label="Claimed — pending verify" value={tallies.CLAIMED} detail="With verification office." />
          <Kpi label="Rejected" value={tallies.REJECTED} detail="Fix & resubmit." />
          <Kpi label="Drafts" value={tallies.DRAFT} detail="Not yet claimed." />
        </div>
      </section>

      <section className="uaf-section">
        <div className="uaf-stepper" style={{ marginBottom: 16, flexWrap: "wrap" }}>
          {REGISTERS.map((r) => (
            <button key={r.key} className="uaf-step" data-state={reg.key === r.key ? "active" : "idle"} onClick={() => setReg(r)}>
              <span className="uaf-step-dot" />
              {r.label}
              {counts[r.model] ? (
                <span className="uaf-status uaf-status-pending">{counts[r.model]}</span>
              ) : null}
            </button>
          ))}
        </div>

        <Panel
          title={reg.label}
          badge={<span className="uaf-status">{rows.length} records</span>}
        >
          <div className="uaf-table-wrap">
            <table className="uaf-table">
              <thead>
                <tr>
                  {officer && <th>Faculty</th>}
                  {reg.columns.filter((c) => c !== "status").map((c) => <th key={c}>{c.replace(/_/g, " ")}</th>)}
                  <th>Status</th><th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.id}>
                    {officer && <td>{r.employee_name}<br /><span className="uaf-muted uaf-mono" style={{ fontSize: 11 }}>{r.p_no}</span></td>}
                    {reg.columns.filter((c) => c !== "status").map((c) => <td key={c}>{cell(r, c)}</td>)}
                    <td>
                      <StatusPill status={r.status} />
                      {r.status === "REJECTED" && r.rejection_reason && (
                        <div className="uaf-muted" style={{ fontSize: 11, marginTop: 4 }}>{r.rejection_reason}</div>
                      )}
                    </td>
                    <td>
                      <span style={{ display: "inline-flex", gap: 6 }}>
                        {!officer && ["DRAFT", "REJECTED"].includes(r.status) && (
                          <button className="uaf-button uaf-button-accent uaf-btn--compact" onClick={() => call(r.id, "submit")}>Submit</button>
                        )}
                        {officer && r.status === "CLAIMED" && (
                          <>
                            <button className="uaf-button uaf-button-accent uaf-btn--compact" onClick={() => call(r.id, "verify")}>Verify</button>
                            <button className="uaf-button uaf-button-secondary uaf-btn--compact"
                              onClick={() => { const reason = prompt("Rejection reason:"); if (reason) call(r.id, "reject", { reason }); }}>
                              Reject
                            </button>
                          </>
                        )}
                      </span>
                    </td>
                  </tr>
                ))}
                {rows.length === 0 && (
                  <tr><td colSpan={reg.columns.length + 2} className="uaf-muted">No records in this register yet.</td></tr>
                )}
              </tbody>
            </table>
          </div>

          <div className="uaf-actions" style={{ marginTop: 16 }}>
            {msg && <span className="uaf-alert" style={{ padding: "8px 14px" }}>{msg}</span>}
            {!officer && !showForm && (
              <button className="uaf-button uaf-button-primary" onClick={() => setShowForm(true)}>+ New record</button>
            )}
          </div>

          {showForm && (
            <div style={{ marginTop: 16, borderTop: "1px solid var(--uaf-gray-400)", paddingTop: 16 }}>
              <div className="uaf-grid uaf-grid-3">
                {reg.fields.map((f) => (
                  <div className="uaf-field" key={f.name}>
                    <label>{f.label}</label>
                    {f.type === "bool" ? (
                      <input type="checkbox" checked={!!form[f.name]}
                        onChange={(e) => setForm({ ...form, [f.name]: e.target.checked })} />
                    ) : f.type === "select" ? (
                      <select className="uaf-input" value={form[f.name] ?? ""}
                        onChange={(e) => setForm({ ...form, [f.name]: e.target.value })}>
                        <option value="">—</option>
                        {f.options!.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
                      </select>
                    ) : (
                      <input className="uaf-input" type={f.type} value={form[f.name] ?? ""}
                        onChange={(e) => setForm({ ...form, [f.name]: f.type === "number" ? Number(e.target.value) : e.target.value })} />
                    )}
                  </div>
                ))}
              </div>
              <div className="uaf-actions">
                <button className="uaf-button uaf-button-primary" onClick={create}>Save draft</button>
                <button className="uaf-button uaf-button-secondary" onClick={() => setShowForm(false)}>Cancel</button>
              </div>
            </div>
          )}
        </Panel>
      </section>
    </>
  );
}
