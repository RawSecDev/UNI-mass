"use client";

import { useEffect, useState } from "react";

import { Hero, Panel } from "@/components/bits";
import { Topbar } from "@/components/topbar";
import { api } from "@/lib/api";

const STEPS = ["Bio", "Qualifications", "Experience", "Contact", "Bank", "Review"];

export default function Profile() {
  const [step, setStep] = useState(0);
  const [emp, setEmp] = useState<any>(null);

  useEffect(() => {
    api<any>("/v1/people/employees/me/").then(setEmp).catch(() => {});
  }, []);

  const filled = (v: any) => v !== null && v !== undefined && v !== "";
  const completion = emp
    ? Math.round(
        ([emp.full_name, emp.cnic, emp.official_email, emp.cell, emp.bank_account].filter(filled).length / 5) * 100,
      )
    : 0;

  const ro = (label: string, value: any, master = false) => (
    <div className="uaf-field" key={label}>
      <label>{label}{master && <span className="uaf-status" style={{ marginLeft: 8 }}>master</span>}</label>
      <input className="uaf-input" defaultValue={value ?? ""} readOnly={master} />
    </div>
  );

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
              key={s}
              className="uaf-step"
              data-state={i === step ? "active" : i < step ? "done" : "idle"}
              onClick={() => setStep(i)}
            >
              <span className="uaf-step-dot" />
              {s}
            </button>
          ))}
          <span style={{ marginLeft: "auto", alignSelf: "center" }} className="uaf-mono uaf-muted">
            {completion}% complete
          </span>
        </div>

        <div className="uaf-grid uaf-grid-2">
          <Panel title={`${STEPS[step]} details`} badge={<span className="uaf-status">fill once</span>} padded>
            {!emp && <p className="uaf-muted">Loading profile…</p>}
            {emp && step === 0 && (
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
            {emp && step === 3 && (
              <>
                {ro("Official email", emp.official_email)}
                {ro("Personal email", emp.personal_email)}
                {ro("Cell", emp.cell)}
                {ro("CNIC", emp.cnic, true)}
                {ro("NTN", emp.ntn)}
              </>
            )}
            {emp && step === 4 && (
              <>
                {ro("Bank", emp.bank_name)}
                {ro("Branch", emp.bank_branch)}
                {ro("Account no.", emp.bank_account, true)}
                {ro("VPF no.", emp.vpf_no, true)}
                {ro("ECR no.", emp.ecr_no, true)}
              </>
            )}
            {(step === 1 || step === 2) && (
              <p className="uaf-muted">
                {step === 1 ? "Qualifications" : "Experience"} records are managed per-row — list + add/edit with evidence upload. (Wired to /api/v1/people/… child tables.)
              </p>
            )}
            {step === 5 && (
              <>
                <div className="uaf-progress" style={{ marginBottom: 14 }}>
                  <span style={{ width: `${completion}%` }} />
                </div>
                <p className="uaf-muted">Profile is {completion}% complete. Required for SAR submission: bio, contact and bank sections.</p>
              </>
            )}
            <div className="uaf-actions">
              <button className="uaf-button uaf-button-secondary" disabled={step === 0} onClick={() => setStep(step - 1)}>Back</button>
              <button className="uaf-button uaf-button-primary" disabled={step === STEPS.length - 1} onClick={() => setStep(step + 1)}>Next</button>
            </div>
          </Panel>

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
        </div>
      </section>
    </>
  );
}
