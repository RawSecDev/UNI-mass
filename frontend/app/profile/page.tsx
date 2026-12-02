"use client";

import { useEffect, useState } from "react";

import { Hero, Panel } from "@/components/bits";
import { Topbar } from "@/components/topbar";
import { api } from "@/lib/api";

// Bank tab hidden per client request — flip SHOW_BANK to restore. Bank fields
// are master-owned (HR) anyway; they still count toward profile completeness.
const SHOW_BANK = false;
const STEPS: { key: string; label: string }[] = [
  { key: "bio", label: "Bio" },
  { key: "quals", label: "Qualifications" },
  { key: "exp", label: "Experience" },
  { key: "contact", label: "Contact" },
  ...(SHOW_BANK ? [{ key: "bank", label: "Bank" }] : []),
  { key: "review", label: "Review" },
];
const MASTER_FIELDS = [
  { key: "full_name", label: "Full name" },
  { key: "designation", label: "Designation" },
  { key: "bps_grade", label: "BPS grade" },
  { key: "date_of_birth", label: "Date of birth" },
  { key: "cnic", label: "CNIC" },
  { key: "ntn", label: "NTN" },
  { key: "bank_account", label: "Bank account" },
  { key: "vpf_no", label: "VPF no." },
  { key: "ecr_no", label: "ECR no." },
];

export default function Profile() {
  const [step, setStep] = useState(0);
  const [emp, setEmp] = useState<any>(null);
  const [requests, setRequests] = useState<any[]>([]);
  const [edit, setEdit] = useState({ personal_email: "", cell: "" });
  const [cr, setCr] = useState({ field: "full_name", new_value: "", reason: "" });
  const [q, setQ] = useState({ degree: "", field: "", institute: "", year: "" });
  const [x, setX] = useState({ organization: "", post: "", from_date: "", to_date: "" });
  const [msg, setMsg] = useState("");

  const [noEmp, setNoEmp] = useState(false);
  const load = () => {
    api<any>("/v1/people/employees/me/").then((e) => {
      setEmp(e);
      setEdit({ personal_email: e.personal_email ?? "", cell: e.cell ?? "" });
    }).catch((err: any) => {
      // no linked employee record (admin/authority-only accounts) — show a
      // proper empty state instead of hanging on "Loading profile…"
      if (String(err?.message ?? "").startsWith("404")) setNoEmp(true);
    });
    api<any[]>("/v1/people/employees/change_requests").then(setRequests).catch(() => {});
  };
  useEffect(load, []);

  const completeness = emp?.completeness?.percent ?? 0;
  const missing: string[] = emp?.completeness?.missing ?? [];

  const ro = (label: string, value: any, master = false) => (
    <div className="uaf-field" key={label}>
      <label>{label}{master && <span className="uaf-status" style={{ marginLeft: 8 }}>master</span>}</label>
      <input className="uaf-input" defaultValue={value ?? ""} readOnly />
    </div>
  );

  const saveContact = async () => {
    setMsg("");
    try {
      const e = await api<any>("/v1/people/employees/me/", { method: "PATCH", body: JSON.stringify(edit) });
      setEmp(e); setMsg("Contact details saved.");
    } catch { setMsg("Save failed."); }
  };

  const submitCr = async () => {
    setMsg("");
    try {
      await api("/v1/people/employees/me/request_change", { method: "POST", body: JSON.stringify(cr) });
      setCr({ ...cr, new_value: "", reason: "" }); setMsg("Change request sent to HR.");
      load();
    } catch (e: any) { setMsg(e.message || "Request failed."); }
  };

  const addRow = async (kind: "qualifications" | "experiences", body: any, reset: () => void) => {
    setMsg("");
    try {
      await api(`/v1/people/employees/me/${kind}`, { method: "POST", body: JSON.stringify(body) });
      reset(); load();
    } catch (e: any) { setMsg(e.message || "Failed."); }
  };

  const delRow = async (kind: "qualifications" | "experiences", id: number) => {
    await api(`/v1/people/employees/me/${kind}`, { method: "DELETE", body: JSON.stringify({ id }) });
    load();
  };

  return (
    <>
      <Topbar />
      <Hero
        compact
        eyebrow="Single source of truth"
        title="My Profile"
        lede="Fill once — every form prefills from here. Master-owned fields are read-only; request changes through HR."
      />
      <section className="uaf-section">
        <div className="uaf-stepper" style={{ marginBottom: 24 }}>
          {STEPS.map((s, i) => (
            <button
              key={s.key}
              className="uaf-step"
              data-state={i === step ? "active" : i < step ? "done" : "idle"}
              onClick={() => setStep(i)}
            >
              <span className="uaf-step-dot" />
              {s.label}
            </button>
          ))}
          <span style={{ marginLeft: "auto", alignSelf: "center" }} className="uaf-mono uaf-muted">
            {completeness}% complete
          </span>
        </div>

        {msg && <p className="uaf-muted" style={{ marginBottom: 12 }}>{msg}</p>}

        <div className="uaf-grid uaf-grid-2">
          <Panel title={`${STEPS[step].label} details`} badge={<span className="uaf-status">fill once</span>} padded>
            {!emp && !noEmp && <p className="uaf-muted">Loading profile…</p>}
            {noEmp && (
              <p className="uaf-muted">
                No employee record is linked to this account — the profile wizard is
                for faculty and staff. Your access comes from admin/authority roles.
              </p>
            )}
            {emp && STEPS[step].key === "bio" && (
              <>
                {ro("Full name", emp.full_name, true)}
                {ro("P.No", emp.p_no, true)}
                {ro("Designation", emp.designation, true)}
                {ro("Appointment type", emp.appointment_type, true)}
                {ro("BPS", emp.bps_grade, true)}
                {ro("Date of birth", emp.date_of_birth, true)}
                {ro("Date of joining", emp.date_of_joining, true)}
                {ro("Retirement / contract expiry", emp.retirement_or_contract_expiry, true)}
                {ro("Length of service", emp.length_of_service)}
              </>
            )}
            {emp && STEPS[step].key === "quals" && (
              <>
                {(emp.qualifications ?? []).map((r: any) => (
                  <div key={r.id} className="uaf-row" style={{ display: "flex", gap: 8, alignItems: "center", marginBottom: 6 }}>
                    <span style={{ flex: 1 }}>{r.degree}{r.institute ? ` — ${r.institute}` : ""}{r.year ? ` (${r.year})` : ""}</span>
                    <button className="uaf-button uaf-button-secondary" onClick={() => delRow("qualifications", r.id)}>×</button>
                  </div>
                ))}
                <div className="uaf-grid uaf-grid-2">
                  <input className="uaf-input" placeholder="Degree" value={q.degree} onChange={(e) => setQ({ ...q, degree: e.target.value })} />
                  <input className="uaf-input" placeholder="Field" value={q.field} onChange={(e) => setQ({ ...q, field: e.target.value })} />
                  <input className="uaf-input" placeholder="Institute" value={q.institute} onChange={(e) => setQ({ ...q, institute: e.target.value })} />
                  <input className="uaf-input" placeholder="Year" value={q.year} onChange={(e) => setQ({ ...q, year: e.target.value })} />
                </div>
                <button className="uaf-button uaf-button-primary" style={{ marginTop: 10 }}
                  onClick={() => addRow("qualifications", q, () => setQ({ degree: "", field: "", institute: "", year: "" }))}>
                  Add qualification
                </button>
              </>
            )}
            {emp && STEPS[step].key === "exp" && (
              <>
                {(emp.experiences ?? []).map((r: any) => (
                  <div key={r.id} className="uaf-row" style={{ display: "flex", gap: 8, alignItems: "center", marginBottom: 6 }}>
                    <span style={{ flex: 1 }}>{r.post} — {r.organization}{r.from_date ? ` (${r.from_date} → ${r.to_date ?? "present"})` : ""}</span>
                    <button className="uaf-button uaf-button-secondary" onClick={() => delRow("experiences", r.id)}>×</button>
                  </div>
                ))}
                <div className="uaf-grid uaf-grid-2">
                  <input className="uaf-input" placeholder="Organization" value={x.organization} onChange={(e) => setX({ ...x, organization: e.target.value })} />
                  <input className="uaf-input" placeholder="Post" value={x.post} onChange={(e) => setX({ ...x, post: e.target.value })} />
                  <input className="uaf-input" type="date" value={x.from_date} onChange={(e) => setX({ ...x, from_date: e.target.value })} />
                  <input className="uaf-input" type="date" value={x.to_date} onChange={(e) => setX({ ...x, to_date: e.target.value })} />
                </div>
                <button className="uaf-button uaf-button-primary" style={{ marginTop: 10 }}
                  onClick={() => addRow("experiences", x, () => setX({ organization: "", post: "", from_date: "", to_date: "" }))}>
                  Add experience
                </button>
              </>
            )}
            {emp && STEPS[step].key === "contact" && (
              <>
                {ro("Official email", emp.official_email, true)}
                <div className="uaf-field">
                  <label>Personal email <span className="uaf-status" style={{ marginLeft: 8 }}>self</span></label>
                  <input className="uaf-input" value={edit.personal_email} onChange={(e) => setEdit({ ...edit, personal_email: e.target.value })} />
                </div>
                <div className="uaf-field">
                  <label>Cell <span className="uaf-status" style={{ marginLeft: 8 }}>self</span></label>
                  <input className="uaf-input" value={edit.cell} onChange={(e) => setEdit({ ...edit, cell: e.target.value })} />
                </div>
                {ro("CNIC", emp.cnic, true)}
                {ro("NTN", emp.ntn)}
                <button className="uaf-button uaf-button-primary" style={{ marginTop: 10 }} onClick={saveContact}>Save contact details</button>
              </>
            )}
            {emp && STEPS[step].key === "bank" && (
              <>
                {ro("Bank", emp.bank_name)}
                {ro("Branch", emp.bank_branch)}
                {ro("Account no.", emp.bank_account, true)}
                {ro("VPF no.", emp.vpf_no, true)}
                {ro("ECR no.", emp.ecr_no, true)}
              </>
            )}
            {emp && STEPS[step].key === "review" && (
              <>
                <div className="uaf-progress" style={{ marginBottom: 14 }}>
                  <span style={{ width: `${completeness}%` }} />
                </div>
                <p className="uaf-muted">
                  Profile is {completeness}% complete.
                  {missing.length > 0 && <> Missing for SAR submission: <b>{missing.join(", ")}</b>.</>}
                  {missing.length === 0 && " All required sections complete — SAR submission unlocked."}
                </p>
              </>
            )}
            <div className="uaf-actions">
              <button className="uaf-button uaf-button-secondary" disabled={step === 0} onClick={() => setStep(step - 1)}>Back</button>
              <button className="uaf-button uaf-button-primary" disabled={step === STEPS.length - 1} onClick={() => setStep(step + 1)}>Next</button>
            </div>
          </Panel>

          <div>
            <Panel title="Employment" badge={<span className="uaf-status">master record</span>} padded>
              {emp ? (
                <>
                  {ro("Department / unit", emp.org_unit_name, true)}
                  {ro("Faculty", emp.faculty_name, true)}
                  {ro("Record source", emp.source, true)}
                  {ro("Verified", emp.verified_at ? new Date(emp.verified_at).toLocaleDateString() : "pending")}
                </>
              ) : (
                <p className="uaf-muted">—</p>
              )}
            </Panel>

            <Panel title="Request a master-field change" badge={<span className="uaf-status">via HR</span>} padded>
              <div className="uaf-field">
                <label>Field</label>
                <select className="uaf-input" value={cr.field} onChange={(e) => setCr({ ...cr, field: e.target.value })}>
                  {MASTER_FIELDS.map((f) => <option key={f.key} value={f.key}>{f.label}</option>)}
                </select>
              </div>
              <div className="uaf-field">
                <label>New value</label>
                <input className="uaf-input" value={cr.new_value} onChange={(e) => setCr({ ...cr, new_value: e.target.value })} />
              </div>
              <div className="uaf-field">
                <label>Reason</label>
                <input className="uaf-input" value={cr.reason} onChange={(e) => setCr({ ...cr, reason: e.target.value })} />
              </div>
              <button className="uaf-button uaf-button-primary" onClick={submitCr}>Send to HR</button>
              {requests.length > 0 && (
                <div style={{ marginTop: 14 }}>
                  {requests.slice(0, 5).map((r: any) => (
                    <div key={r.id} className="uaf-row" style={{ display: "flex", gap: 8, marginBottom: 6 }}>
                      <span style={{ flex: 1 }} className="uaf-muted">{r.field} → {r.new_value}</span>
                      <span className="uaf-status">{r.approved === null ? "pending" : r.approved ? "approved" : "rejected"}</span>
                    </div>
                  ))}
                </div>
              )}
            </Panel>
          </div>
        </div>
      </section>
    </>
  );
}
