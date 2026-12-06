"use client";

import { useEffect, useMemo, useState } from "react";

import { Hero, Kpi, Panel, StatusPill } from "@/components/bits";
import { RegisterForm } from "@/components/register-form";
import { api, uploadApi } from "@/lib/api";
import { REGISTERS } from "@/lib/registers";

/** Events — the faculty datapool entry surface.
 *  Datapool-first (multi-reports.md §6.2): records are entered into the pool
 *  registers directly, independent of any report. They start as drafts,
 *  get claimed, ORIC verifies them — and verified rows are what every
 *  future report (SAR/HEC/QEC) is computed from. */
export default function Events() {
  const [reg, setReg] = useState(REGISTERS[0]);
  const [rows, setRows] = useState<any[]>([]);
  const [counts, setCounts] = useState<Record<string, number>>({});
  const [form, setForm] = useState<Record<string, any>>({});
  const [showForm, setShowForm] = useState(false);
  const [hasEmployee, setHasEmployee] = useState<boolean | null>(null);
  const [msg, setMsg] = useState("");

  const load = () =>
    api<any>(`/v1/oric/${reg.key}?page_size=100`)
      .then((d) => setRows(d.results ?? []))
      .catch(() => setRows([]));

  useEffect(() => {
    api("/v1/people/employees/me/")
      .then(() => setHasEmployee(true))
      .catch((e) => setHasEmployee(!String(e?.message ?? "").startsWith("404")));
    api<any>("/v1/dashboard").then((d) => {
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

  async function create(evidenceFile?: File | null) {
    try {
      const rec = await api<any>(`/v1/oric/${reg.key}`, { method: "POST", body: JSON.stringify(form) });
      let evidenceNote = "";
      if (evidenceFile && rec?.id) {
        const uploaded = await uploadApi("/v1/evidence/files/upload", evidenceFile);
        await api(`/v1/evidence/files/${uploaded.id}/link`, {
          method: "POST",
          body: JSON.stringify({ model: reg.model, object_id: rec.id, label: `${reg.label} evidence` }),
        });
        evidenceNote = " Evidence file attached privately.";
      }
      setForm({}); setMsg(`Saved as draft — add another, or Submit it for verification when ready.${evidenceNote}`);
      await load();
    } catch (e: any) { setMsg(e.message); }
  }

  async function harvestDoi() {
    const doi = prompt("Paste the DOI (e.g. 10.1038/nature12373):");
    if (!doi) return;
    try {
      const d = await api<any>("/v1/oric/publications/harvest", { method: "POST", body: JSON.stringify({ doi }) });
      setForm({ ...d, evidence_url: "" });
      setShowForm(true);
      setMsg(`Fetched from Crossref — review and save. ${d.author_count ?? 0} authors on record.`);
    } catch (e: any) { alert(e.message); }
  }

  async function harvestOrcid() {
    if (!confirm("Import your public ORCID works as draft publications? Duplicates are skipped.")) return;
    try {
      const d = await api<any>("/v1/oric/publications/harvest_orcid", { method: "POST", body: JSON.stringify({}) });
      setMsg(d.detail);
      await load();
    } catch (e: any) { alert(e.message); }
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
      <Hero
        compact
        eyebrow="My data pool — year-round capture"
        title="Enter once, reuse everywhere."
        lede="Everything you record here builds your verified pool — publications, grants, supervision, outreach. Reports are generated from this pool automatically; you never fill a proforma by hand."
      />
      <section className="um-section">
        <div className="um-grid um-grid-4">
          <Kpi label="Verified" value={tallies.VERIFIED} detail="Locked into your pool — feeds reports." />
          <Kpi label="Claimed — pending verify" value={tallies.CLAIMED} detail="With the verification office." />
          <Kpi label="Rejected" value={tallies.REJECTED} detail="Fix & resubmit." />
          <Kpi label="Drafts" value={tallies.DRAFT} detail="Not yet submitted." />
        </div>
      </section>

      <section className="um-section">
        <div className="um-stepper" style={{ marginBottom: 16, flexWrap: "wrap" }}>
          {REGISTERS.map((r) => (
            <button key={r.key} className="um-step" data-state={reg.key === r.key ? "active" : "idle"} onClick={() => setReg(r)}>
              <span className="um-step-dot" />
              {r.label}
              {counts[r.model] ? (
                <span className="um-status um-status-pending">{counts[r.model]}</span>
              ) : null}
            </button>
          ))}
        </div>

        <Panel
          title={reg.label}
          badge={<span className="um-status">{rows.length} records</span>}
        >
          <div className="um-table-wrap">
            <table className="um-table">
              <thead>
                <tr>
                  {reg.columns.filter((c) => c !== "status").map((c) => <th key={c}>{c.replace(/_/g, " ")}</th>)}
                  <th>Status</th><th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.id}>
                    {reg.columns.filter((c) => c !== "status").map((c) => <td key={c}>{cell(r, c)}</td>)}
                    <td>
                      <StatusPill status={r.status} />
                      {r.status === "REJECTED" && r.rejection_reason && (
                        <div className="um-muted" style={{ fontSize: 11, marginTop: 4 }}>{r.rejection_reason}</div>
                      )}
                      {r.status === "QUERIED" && r.verification_note && (
                        <div className="um-muted" style={{ fontSize: 11, marginTop: 4 }}>Office asks: {r.verification_note}</div>
                      )}
                    </td>
                    <td>
                      {["DRAFT", "REJECTED", "QUERIED"].includes(r.status) && (
                        <button className="um-button um-button-accent um-btn--compact" onClick={() => call(r.id, "submit")}>{r.status === "QUERIED" ? "Resubmit" : "Submit"}</button>
                      )}
                      {["CLAIMED", "VERIFIED"].includes(r.status) && (
                        <span className="um-muted" style={{ fontSize: 11 }}>Locked — office must query/reject first</span>
                      )}
                    </td>
                  </tr>
                ))}
                {rows.length === 0 && (
                  <tr><td colSpan={reg.columns.length + 1} className="um-muted">
                    Nothing here yet — click "+ New record" and enter your first {reg.label.toLowerCase().replace(/s$/, "")}.
                  </td></tr>
                )}
              </tbody>
            </table>
          </div>

          <div className="um-actions" style={{ marginTop: 16 }}>
            {msg && <span className="um-alert" style={{ padding: "8px 14px" }}>{msg}</span>}
            {hasEmployee === true && !showForm && (
              <button className="um-button um-button-primary" onClick={() => setShowForm(true)}>+ New record</button>
            )}
            {hasEmployee === true && !showForm && reg.key === "publications" && (
              <>
                <button className="um-button um-button-secondary" onClick={harvestDoi}>⌁ Fetch by DOI</button>
                <button className="um-button um-button-secondary" onClick={harvestOrcid}>⌁ Import from ORCID</button>
              </>
            )}
            {hasEmployee === false && (
              <span className="um-muted" style={{ fontSize: 12 }}>
                Your account has no employee profile yet — records are filed under a faculty/staff profile.
              </span>
            )}
          </div>

          {showForm && (
            <div style={{ marginTop: 16, borderTop: "1px solid var(--um-gray-400)", paddingTop: 16 }}>
              <RegisterForm reg={reg} form={form} setForm={setForm} onSave={create} onCancel={() => setShowForm(false)} />
            </div>
          )}
        </Panel>
      </section>
    </>
  );
}
