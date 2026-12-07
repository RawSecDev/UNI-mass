"use client";

import { useEffect, useState } from "react";

import { Hero, Panel } from "@/components/bits";
import { CvActions } from "@/components/cv-actions";
import { LockBadge } from "@/components/lock-badge";
import { api } from "@/lib/api";

// Bank/payroll fields (bank_*, vpf_no, ecr_no) removed per client request —
// data stays in the Employee model; restore the step + REQUIRED_CORE_FIELDS
// entry from git history if the client reintroduces payroll.
const STEPS: { key: string; label: string }[] = [
  { key: "bio", label: "Bio" },
  { key: "quals", label: "Qualifications" },
  { key: "exp", label: "Experience" },
  { key: "contact", label: "Contact" },
  { key: "review", label: "Review" },
];
const MASTER_FIELDS = [
  { key: "full_name", label: "Full name" },
  { key: "designation", label: "Designation" },
  { key: "bps_grade", label: "BPS grade" },
  { key: "date_of_birth", label: "Date of birth" },
  { key: "cnic", label: "CNIC" },
  { key: "ntn", label: "NTN" },
];

export default function Profile() {
  const [step, setStep] = useState(0);
  const [emp, setEmp] = useState<any>(null);
  const [requests, setRequests] = useState<any[]>([]);
  const [edit, setEdit] = useState<Record<string, string>>({ personal_email: "", cell: "" });
  const [cr, setCr] = useState({ field: "full_name", new_value: "", reason: "" });
  const [q, setQ] = useState({ degree: "", degree_type: "", field: "", institute: "", year: "" });
  const [x, setX] = useState({ organization: "", post: "", from_date: "", to_date: "" });
  const [msg, setMsg] = useState("");

  const [noEmp, setNoEmp] = useState(false);
  const load = () => {
    api<any>("/v1/people/employees/me/").then((e) => {
      setEmp(e);
      setEdit({
        personal_email: e.personal_email ?? "", cell: e.cell ?? "",
        postal_address: e.postal_address ?? "",
        gender: e.gender ?? "", father_name: e.father_name ?? "",
        domicile: e.domicile ?? "", nationality: e.nationality ?? "",
        marital_status: e.marital_status ?? "",
        orcid: e.orcid ?? "", google_scholar_id: e.google_scholar_id ?? "",
        scopus_id: e.scopus_id ?? "", wos_researcher_id: e.wos_researcher_id ?? "",
      });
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
    <div className="um-field" key={label}>
      <label>{label}{master && <span style={{ marginLeft: 8 }}><LockBadge /></span>}</label>
      <input className="um-input" defaultValue={value ?? ""} readOnly />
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
    setMsg("");
    try {
      await api(`/v1/people/employees/me/${kind}`, { method: "DELETE", body: JSON.stringify({ id }) });
      load();
    } catch (e: any) { setMsg(e.message || "Delete failed."); }
  };

  const claimRow = async (kind: "qualifications" | "experiences", id: number) => {
    setMsg("");
    try {
      await api(`/v1/people/profile-records/${kind}/${id}/`, { method: "POST", body: JSON.stringify({ action: "claim" }) });
      setMsg("Submitted for HR verification.");
      load();
    } catch (e: any) { setMsg(e.message || "Submit failed."); }
  };

  const rowStatus = (r: any) => (
    <span className="um-status" style={{ fontSize: 11 }}>{r.status ?? "DRAFT"}</span>
  );

  return (
    <>
      <Hero
        compact
        eyebrow="Single source of truth"
        title="My Profile"
        lede="Fill once — every form prefills from here. Master-owned fields are read-only; request changes through HR."
        actions={emp && (
          <>
            <CvActions />
          </>
        )}
      />
      <section className="um-section">
        <div className="um-stepper" style={{ marginBottom: 24 }}>
          {STEPS.map((s, i) => (
            <button
              key={s.key}
              className="um-step"
              data-state={i === step ? "active" : i < step ? "done" : "idle"}
              onClick={() => setStep(i)}
            >
              <span className="um-step-dot" />
              {s.label}
            </button>
          ))}
          <span style={{ marginLeft: "auto", alignSelf: "center" }} className="um-mono um-muted">
            {completeness}% complete
          </span>
        </div>

        {msg && <p className="um-muted" style={{ marginBottom: 12 }}>{msg}</p>}

        <div className="um-grid um-grid-2">
          <Panel title={`${STEPS[step].label} details`} badge={<span className="um-status">fill once</span>} padded>
            {!emp && !noEmp && <p className="um-muted">Loading profile…</p>}
            {noEmp && (
              <p className="um-muted">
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
                  <div key={r.id} className="um-row" style={{ display: "flex", gap: 8, alignItems: "center", marginBottom: 6 }}>
                    <span style={{ flex: 1 }}>{r.degree}{r.institute ? ` — ${r.institute}` : ""}{r.year ? ` (${r.year})` : ""}</span>
                    {rowStatus(r)}
                    {["DRAFT", "REJECTED", "QUERIED", undefined].includes(r.status) && (
                      <button className="um-button um-button-accent um-btn--compact" onClick={() => claimRow("qualifications", r.id)}>Submit</button>
                    )}
                    {["DRAFT", "REJECTED", "QUERIED", undefined].includes(r.status) && (
                      <button className="um-button um-button-secondary" onClick={() => delRow("qualifications", r.id)}>×</button>
                    )}
                  </div>
                ))}
                <div className="um-grid um-grid-2">
                  <input className="um-input" placeholder="Degree" value={q.degree} onChange={(e) => setQ({ ...q, degree: e.target.value })} />
                  <select className="um-input" value={q.degree_type} onChange={(e) => setQ({ ...q, degree_type: e.target.value })}>
                    <option value="">Degree type</option><option value="BS">BS</option><option value="MS">MS</option><option value="MPHIL">MPhil</option><option value="PHD">PhD</option><option value="POSTDOC">Postdoc</option>
                  </select>
                  <input className="um-input" placeholder="Field" value={q.field} onChange={(e) => setQ({ ...q, field: e.target.value })} />
                  <input className="um-input" placeholder="Institute" value={q.institute} onChange={(e) => setQ({ ...q, institute: e.target.value })} />
                  <input className="um-input" placeholder="Year" value={q.year} onChange={(e) => setQ({ ...q, year: e.target.value })} />
                </div>
                <button className="um-button um-button-primary" style={{ marginTop: 10 }}
                  onClick={() => addRow("qualifications", q, () => setQ({ degree: "", degree_type: "", field: "", institute: "", year: "" }))}>
                  Add qualification
                </button>
              </>
            )}
            {emp && STEPS[step].key === "exp" && (
              <>
                {(emp.experiences ?? []).map((r: any) => (
                  <div key={r.id} className="um-row" style={{ display: "flex", gap: 8, alignItems: "center", marginBottom: 6 }}>
                    <span style={{ flex: 1 }}>{r.post} — {r.organization}{r.from_date ? ` (${r.from_date} → ${r.to_date ?? "present"})` : ""}</span>
                    {rowStatus(r)}
                    {["DRAFT", "REJECTED", "QUERIED", undefined].includes(r.status) && (
                      <button className="um-button um-button-accent um-btn--compact" onClick={() => claimRow("experiences", r.id)}>Submit</button>
                    )}
                    {["DRAFT", "REJECTED", "QUERIED", undefined].includes(r.status) && (
                      <button className="um-button um-button-secondary" onClick={() => delRow("experiences", r.id)}>×</button>
                    )}
                  </div>
                ))}
                <div className="um-grid um-grid-2">
                  <input className="um-input" placeholder="Organization" value={x.organization} onChange={(e) => setX({ ...x, organization: e.target.value })} />
                  <input className="um-input" placeholder="Post" value={x.post} onChange={(e) => setX({ ...x, post: e.target.value })} />
                  <input className="um-input" type="date" value={x.from_date} onChange={(e) => setX({ ...x, from_date: e.target.value })} />
                  <input className="um-input" type="date" value={x.to_date} onChange={(e) => setX({ ...x, to_date: e.target.value })} />
                </div>
                <button className="um-button um-button-primary" style={{ marginTop: 10 }}
                  onClick={() => addRow("experiences", x, () => setX({ organization: "", post: "", from_date: "", to_date: "" }))}>
                  Add experience
                </button>
              </>
            )}
            {emp && STEPS[step].key === "contact" && (
              <>
                {ro("Official email", emp.official_email, true)}
                <div className="um-field">
                  <label>Personal email <span className="um-status" style={{ marginLeft: 8 }}>self</span></label>
                  <input className="um-input" value={edit.personal_email} onChange={(e) => setEdit({ ...edit, personal_email: e.target.value })} />
                </div>
                <div className="um-field">
                  <label>Cell <span className="um-status" style={{ marginLeft: 8 }}>self</span></label>
                  <input className="um-input" value={edit.cell} onChange={(e) => setEdit({ ...edit, cell: e.target.value })} />
                </div>
                {ro("CNIC", emp.cnic, true)}
                {ro("NTN", emp.ntn)}
                <div className="um-field">
                  <label>Postal address <span className="um-status" style={{ marginLeft: 8 }}>self</span></label>
                  <input className="um-input" value={edit.postal_address ?? ""} onChange={(e) => setEdit({ ...edit, postal_address: e.target.value })} />
                </div>
                <div className="um-field">
                  <label>Father's name <span className="um-status" style={{ marginLeft: 8 }}>self</span></label>
                  <input className="um-input" value={edit.father_name ?? ""} onChange={(e) => setEdit({ ...edit, father_name: e.target.value })} />
                </div>
                <div className="um-field">
                  <label>Gender</label>
                  <select className="um-input" value={edit.gender ?? ""} onChange={(e) => setEdit({ ...edit, gender: e.target.value })}>
                    <option value="">—</option><option value="MALE">Male</option><option value="FEMALE">Female</option><option value="OTHER">Other</option>
                  </select>
                </div>
                <div className="um-field">
                  <label>Domicile</label>
                  <input className="um-input" value={edit.domicile ?? ""} onChange={(e) => setEdit({ ...edit, domicile: e.target.value })} />
                </div>
                <div className="um-field">
                  <label>Nationality</label>
                  <input className="um-input" value={edit.nationality ?? ""} onChange={(e) => setEdit({ ...edit, nationality: e.target.value })} />
                </div>
                <div className="um-field">
                  <label>Marital status</label>
                  <select className="um-input" value={edit.marital_status ?? ""} onChange={(e) => setEdit({ ...edit, marital_status: e.target.value })}>
                    <option value="">—</option><option value="SINGLE">Single</option><option value="MARRIED">Married</option>
                  </select>
                </div>
                <div className="um-field">
                  <label>ORCID iD <span className="um-status" style={{ marginLeft: 8 }}>auto-harvest key</span></label>
                  <input className="um-input" placeholder="0000-0002-1825-0097" value={edit.orcid ?? ""} onChange={(e) => setEdit({ ...edit, orcid: e.target.value })} />
                </div>
                <div className="um-field">
                  <label>Google Scholar ID</label>
                  <input className="um-input" value={edit.google_scholar_id ?? ""} onChange={(e) => setEdit({ ...edit, google_scholar_id: e.target.value })} />
                </div>
                <div className="um-field">
                  <label>Scopus ID</label>
                  <input className="um-input" value={edit.scopus_id ?? ""} onChange={(e) => setEdit({ ...edit, scopus_id: e.target.value })} />
                </div>
                <div className="um-field">
                  <label>WoS ResearcherID</label>
                  <input className="um-input" value={edit.wos_researcher_id ?? ""} onChange={(e) => setEdit({ ...edit, wos_researcher_id: e.target.value })} />
                </div>
                <button className="um-button um-button-primary" style={{ marginTop: 10 }} onClick={saveContact}>Save my details</button>
              </>
            )}
            {emp && STEPS[step].key === "review" && (
              <>
                <div className="um-progress" style={{ marginBottom: 14 }}>
                  <span style={{ width: `${completeness}%` }} />
                </div>
                <p className="um-muted">
                  Profile is {completeness}% complete.
                  {missing.length > 0 && <> Missing for SAR submission: <b>{missing.join(", ")}</b>.</>}
                  {missing.length === 0 && " All required sections complete — SAR submission unlocked."}
                </p>
              </>
            )}
            <div className="um-actions">
              <button className="um-button um-button-secondary" disabled={step === 0} onClick={() => setStep(step - 1)}>Back</button>
              <button className="um-button um-button-primary" disabled={step === STEPS.length - 1} onClick={() => setStep(step + 1)}>Next</button>
            </div>
          </Panel>

          <div>
            <Panel title="Employment" badge={<LockBadge />} padded>
              {emp ? (
                <>
                  {ro("Department / unit", emp.org_unit_name, true)}
                  {ro("Faculty", emp.faculty_name, true)}
                  {ro("Record source", emp.source, true)}
                  {ro("Verified", emp.verified_at ? new Date(emp.verified_at).toLocaleDateString() : "pending")}
                </>
              ) : (
                <p className="um-muted">—</p>
              )}
            </Panel>

            <Panel title="Request a master-field change" badge={<span className="um-status">via HR</span>} padded>
              <div className="um-field">
                <label>Field</label>
                <select className="um-input" value={cr.field} onChange={(e) => setCr({ ...cr, field: e.target.value })}>
                  {MASTER_FIELDS.map((f) => <option key={f.key} value={f.key}>{f.label}</option>)}
                </select>
              </div>
              <div className="um-field">
                <label>New value</label>
                <input className="um-input" value={cr.new_value} onChange={(e) => setCr({ ...cr, new_value: e.target.value })} />
              </div>
              <div className="um-field">
                <label>Reason</label>
                <input className="um-input" value={cr.reason} onChange={(e) => setCr({ ...cr, reason: e.target.value })} />
              </div>
              <button className="um-button um-button-primary" onClick={submitCr}>Send to HR</button>
              {requests.length > 0 && (
                <div style={{ marginTop: 14 }}>
                  {requests.slice(0, 5).map((r: any) => (
                    <div key={r.id} className="um-row" style={{ display: "flex", gap: 8, marginBottom: 6 }}>
                      <span style={{ flex: 1 }} className="um-muted">{r.field} → {r.new_value}</span>
                      <span className="um-status">{r.approved === null ? "pending" : r.approved ? "approved" : "rejected"}</span>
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
