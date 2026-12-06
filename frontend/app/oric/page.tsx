"use client";

import { useEffect, useMemo, useState } from "react";

import { Hero, Kpi, Panel, StatusPill } from "@/components/bits";
import { RegisterForm } from "@/components/register-form";
import { api, uploadApi } from "@/lib/api";
import { REGISTERS } from "@/lib/registers";

export default function Oric() {
  const [reg, setReg] = useState(REGISTERS[0]);
  const [rows, setRows] = useState<any[]>([]);
  const [counts, setCounts] = useState<Record<string, number>>({});
  const [form, setForm] = useState<Record<string, any>>({});
  const [showForm, setShowForm] = useState(false);
  const [officer, setOfficer] = useState(false);
  const [hasEmployee, setHasEmployee] = useState<boolean | null>(null);
  const [msg, setMsg] = useState("");

  const load = () =>
    api<any>(`/v1/oric/${reg.key}?page_size=100`)
      .then((d) => setRows(d.results ?? []))
      .catch(() => setRows([]));

  useEffect(() => {
    api<any>("/v1/accounts/me/").then((d) => {
      const rs = (d.roles ?? []).map((r: any) => (typeof r === "string" ? r : r.role));
      setOfficer(rs.includes("ORIC") || rs.includes("ADMIN"));
    }).catch(() => {});
    // 404 = no employee profile → can't file records; other errors stay optimistic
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
      setForm({}); setMsg(`Saved as draft — add another record, or Cancel when done.${evidenceNote}`);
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
      <Hero
        compact
        eyebrow="ORIC — year-round capture"
        title="Research activity, appraisal-ready."
        lede="Record once, verify once. Only verified activity feeds your SAR and KPI dashboards."
      />
      <section className="um-section">
        <div className="um-grid um-grid-4">
          <Kpi label="Verified" value={tallies.VERIFIED} detail="Feeds SAR automatically." />
          <Kpi label="Claimed — pending verify" value={tallies.CLAIMED} detail="With verification office." />
          <Kpi label="Rejected" value={tallies.REJECTED} detail="Fix & resubmit." />
          <Kpi label="Drafts" value={tallies.DRAFT} detail="Not yet claimed." />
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
                  {officer && <th>Faculty</th>}
                  {reg.columns.filter((c) => c !== "status").map((c) => <th key={c}>{c.replace(/_/g, " ")}</th>)}
                  <th>Status</th><th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.id}>
                    {officer && <td>{r.employee_name}<br /><span className="um-muted um-mono" style={{ fontSize: 11 }}>{r.p_no}</span></td>}
                    {reg.columns.filter((c) => c !== "status").map((c) => <td key={c}>{cell(r, c)}</td>)}
                    <td>
                      <StatusPill status={r.status} />
                      {r.status === "REJECTED" && r.rejection_reason && (
                        <div className="um-muted" style={{ fontSize: 11, marginTop: 4 }}>{r.rejection_reason}</div>
                      )}
                    </td>
                    <td>
                      <span style={{ display: "inline-flex", gap: 6 }}>
                        {!officer && ["DRAFT", "REJECTED", "QUERIED"].includes(r.status) && (
                          <button className="um-button um-button-accent um-btn--compact" onClick={() => call(r.id, "submit")}>Submit</button>
                        )}
                        {officer && r.status === "CLAIMED" && (
                          <>
                            <button className="um-button um-button-accent um-btn--compact" onClick={() => call(r.id, "verify")}>Verify</button>
                            <button className="um-button um-button-secondary um-btn--compact"
                              onClick={() => { const note = prompt("Query for the faculty member:"); if (note) call(r.id, "query", { note }); }}>
                              Query
                            </button>
                            <button className="um-button um-button-secondary um-btn--compact"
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
                  <tr><td colSpan={reg.columns.length + 2} className="um-muted">No records in this register yet.</td></tr>
                )}
              </tbody>
            </table>
          </div>

          <div className="um-actions" style={{ marginTop: 16 }}>
            {msg && <span className="um-alert" style={{ padding: "8px 14px" }}>{msg}</span>}
            {!officer && hasEmployee === true && !showForm && (
              <button className="um-button um-button-primary" onClick={() => setShowForm(true)}>+ New record</button>
            )}
            {!officer && hasEmployee === false && (
              <span className="um-muted" style={{ fontSize: 12 }}>
                Your account has no employee profile — ORIC records are filed under a faculty/staff profile.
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
