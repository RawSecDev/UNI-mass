"use client";

import { useEffect, useMemo, useState } from "react";

import { Hero, Panel } from "@/components/bits";
import { api } from "@/lib/api";

type Employee = {
  id: string;
  p_no: string;
  full_name: string;
  designation: string;
  appointment_type: string;
  bps_grade: string | null;
  org_unit_name: string;
  faculty_name: string;
  official_email: string;
  is_active: boolean;
};

type OrgOption = {
  id: string;
  name: string;
  code?: string;
  faculty?: string | null;
  faculty_name?: string | null;
  parent?: string | null;
  parent_name?: string | null;
  kind?: string;
  kind_display?: string;
};

const ROLES = [
  ["FACULTY", "Faculty / Staff"],
  ["HOD", "HoD / Chairman / Director"],
  ["PRINCIPAL", "Principal"],
  ["DEAN", "Dean"],
  ["ORIC", "ORIC Officer"],
  ["VC", "Vice Chancellor"],
  ["REGISTRAR", "Registrar / HR"],
  ["ADMIN", "System Administrator"],
  ["AUDITOR", "Auditor"],
  ["GRIEVANCE", "Grievance Committee"],
  ["LAB_CLIENT", "Lab Client"],
];

const DESIGNATIONS = [
  ["LECTURER", "Lecturer"],
  ["ASST_PROF", "Assistant Professor"],
  ["ASSOC_PROF", "Associate Professor"],
  ["PROFESSOR", "Professor"],
  ["OTHER_STAFF", "Other Staff"],
];

const APPOINTMENTS = [
  ["BPS_REGULAR", "BPS (Regular)"],
  ["BPS_PROBATION", "BPS (Probation)"],
  ["TENURED", "Tenured"],
  ["TTS", "TTS"],
];

const emptyForm = {
  full_name: "",
  email: "",
  password: "",
  role: "FACULTY",
  designation: "LECTURER",
  appointment_type: "BPS_REGULAR",
  bps_grade: "18",
  faculty: "",
  org_unit: "",
};

function resultsOf<T>(data: any): T[] {
  return data?.results ?? data ?? [];
}

export default function Directory() {
  const [items, setItems] = useState<Employee[]>([]);
  const [faculties, setFaculties] = useState<OrgOption[]>([]);
  const [units, setUnits] = useState<OrgOption[]>([]);
  const [q, setQ] = useState("");
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState("");
  const [showNew, setShowNew] = useState(false);
  const [creating, setCreating] = useState(false);
  const [created, setCreated] = useState<any>(null);
  const [copied, setCopied] = useState(false);
  const [form, setForm] = useState<any>({ ...emptyForm });

  useEffect(() => {
    setLoading(true);
    const t = setTimeout(() => {
      api<any>(`/v1/people/employees/?search=${encodeURIComponent(q)}&page_size=100`)
        .then((d) => { setItems(resultsOf<Employee>(d)); setErr(""); })
        .catch((e) => setErr(e.message || "Could not load directory."))
        .finally(() => setLoading(false));
    }, 250);
    return () => clearTimeout(t);
  }, [q]);

  useEffect(() => {
    Promise.all([
      api<any>("/v1/org/faculties/?page_size=200").catch(() => []),
      api<any>("/v1/org/units/?page_size=200").catch(() => []),
    ]).then(([f, u]) => {
      const byName = (a: OrgOption, b: OrgOption) => a.name.localeCompare(b.name);
      setFaculties(resultsOf<OrgOption>(f).sort(byName));
      setUnits(resultsOf<OrgOption>(u).sort(byName));
    });
  }, []);

  const visibleUnits = useMemo(() => {
    if (!form.faculty) return units;
    return units.filter((u) => !u.faculty || u.faculty === form.faculty);
  }, [units, form.faculty]);

  const groupedUnits = useMemo(() => {
    const groups = new Map<string, OrgOption[]>();
    for (const unit of visibleUnits) {
      const label = unit.faculty_name || "University-wide offices, centres & colleges";
      groups.set(label, [...(groups.get(label) || []), unit]);
    }
    return Array.from(groups.entries()).sort(([a], [b]) => a.localeCompare(b));
  }, [visibleUnits]);

  function unitLabel(unit: OrgOption) {
    const kind = unit.kind_display ? ` (${unit.kind_display})` : "";
    const name = unit.parent_name ? `${unit.parent_name} → ${unit.name}` : unit.name;
    return `${name}${kind}`;
  }

  function update(key: string, value: string) {
    setForm((current: any) => {
      const next = { ...current, [key]: value };
      if (key === "faculty") next.org_unit = "";
      if (key === "org_unit") {
        const selected = units.find((unit) => unit.id === value);
        if (selected?.faculty) next.faculty = selected.faculty;
      }
      return next;
    });
  }

  async function createAccount(e: React.FormEvent) {
    e.preventDefault();
    setErr("");
    setCreated(null);
    setCopied(false);
    setCreating(true);
    try {
      const payload: any = {};
      for (const [key, value] of Object.entries(form)) {
        if (value !== "" && value != null) payload[key] = value;
      }
      if (!payload.bps_grade) delete payload.bps_grade;
      const r = await api<any>("/v1/people/employees/create_with_account", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setCreated(r);
      setForm({ ...emptyForm });
      setItems((current) => [r, ...current]);
    } catch (x: any) {
      setErr(x.message || "Could not create the test account.");
    } finally {
      setCreating(false);
    }
  }

  async function copyLogin() {
    if (!created?.login) return;
    const text = `Email: ${created.login.email}\nPassword: ${created.login.password}`;
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      window.prompt("Copy login details", text);
    }
  }

  return (
    <>
      <Hero
        compact
        eyebrow="Employee directory"
        title="Directory"
        lede="People within your jurisdiction — search by name, P.No or official email."
      />
      <section className="um-section">
        <Panel
          title={`Employees (${items.length})`}
          badge={<span style={{ display: "flex", gap: 8, alignItems: "center" }}>
            <span className="um-status">your jurisdiction</span>
            <button type="button" className="um-button um-button-primary um-btn--compact" onClick={() => setShowNew(!showNew)}>
              {showNew ? "Close" : "+ Quick test user"}
            </button>
          </span>}
        >
          <div style={{ marginBottom: 12 }}>
            <input
              className="um-input"
              style={{ maxWidth: 380 }}
              placeholder="Search name, P.No, or email…"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              autoFocus
            />
          </div>

          {showNew && (
            <div className="um-test-account-panel">
              <div className="um-test-account-head">
                <div>
                  <strong>Temporary test account provisioning</strong>
                  <p className="um-muted">
                    Creates a login-linked employee immediately — no signup, invitation, claim, or OTP step.
                    Enabled only because this is the development environment.
                  </p>
                </div>
                <span className="um-status um-status-pending">temporary testing tool</span>
              </div>

              <form className="um-test-account-grid" onSubmit={createAccount}>
                <div className="um-field">
                  <label>Full name *</label>
                  <input className="um-input" required placeholder="Test Faculty One" value={form.full_name}
                    onChange={(e) => update("full_name", e.target.value)} />
                </div>
                <div className="um-field">
                  <label>Email</label>
                  <input className="um-input" type="email" placeholder="blank = auto-generate" value={form.email}
                    onChange={(e) => update("email", e.target.value)} />
                </div>
                <div className="um-field">
                  <label>Password</label>
                  <input className="um-input" placeholder="blank = Test@12345" value={form.password}
                    onChange={(e) => update("password", e.target.value)} />
                </div>
                <div className="um-field">
                  <label>Role</label>
                  <select className="um-select" value={form.role} onChange={(e) => update("role", e.target.value)}>
                    {ROLES.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
                  </select>
                </div>
                <div className="um-field">
                  <label>Designation</label>
                  <select className="um-select" value={form.designation} onChange={(e) => update("designation", e.target.value)}>
                    {DESIGNATIONS.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
                  </select>
                </div>
                <div className="um-field">
                  <label>Appointment</label>
                  <select className="um-select" value={form.appointment_type} onChange={(e) => update("appointment_type", e.target.value)}>
                    {APPOINTMENTS.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
                  </select>
                </div>
                <div className="um-field">
                  <label>BPS grade</label>
                  <input className="um-input" type="number" min="1" max="22" value={form.bps_grade}
                    onChange={(e) => update("bps_grade", e.target.value)} />
                </div>
                <div className="um-field">
                  <label>Faculty</label>
                  <select className="um-select" value={form.faculty} onChange={(e) => update("faculty", e.target.value)}>
                    <option value="">Unassigned</option>
                    {faculties.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
                  </select>
                </div>
                <div className="um-field">
                  <label>Department / unit</label>
                  <select className="um-select" value={form.org_unit} onChange={(e) => update("org_unit", e.target.value)}>
                    <option value="">Unassigned</option>
                    {groupedUnits.map(([group, groupUnits]) => (
                      <optgroup key={group} label={group}>
                        {groupUnits.map((u) => <option key={u.id} value={u.id}>{unitLabel(u)}</option>)}
                      </optgroup>
                    ))}
                  </select>
                </div>
                <div className="um-field um-test-account-action">
                  <button className="um-button um-button-primary" type="submit" disabled={creating}>
                    {creating ? "Creating…" : "Create test account"}
                  </button>
                </div>
              </form>

              {created?.login && (
                <div className="um-created-login">
                  <div>
                    <strong>Account ready — sign in immediately</strong>
                    <div className="um-mono">{created.login.email} / {created.login.password}</div>
                  </div>
                  <button type="button" className="um-button um-button-secondary um-btn--compact" onClick={copyLogin}>
                    {copied ? "Copied" : "Copy login"}
                  </button>
                </div>
              )}
            </div>
          )}

          {err && <p className="um-status um-status-overdue">{err}</p>}
          <div className="um-table-wrap">
            <table className="um-table">
              <thead>
                <tr>
                  <th>P.No</th><th>Name</th><th>Designation</th><th>BPS</th>
                  <th>Department</th><th>Faculty</th><th>Email</th><th>Status</th>
                </tr>
              </thead>
              <tbody>
                {items.map((e) => (
                  <tr key={e.id}>
                    <td className="um-mono">{e.p_no}</td>
                    <td><strong>{e.full_name}</strong></td>
                    <td>{e.designation}</td>
                    <td>{e.bps_grade ?? "—"}</td>
                    <td>{e.org_unit_name || "—"}</td>
                    <td>{e.faculty_name || "—"}</td>
                    <td><a href={`mailto:${e.official_email}`}>{e.official_email}</a></td>
                    <td>
                      <span className={`um-status ${e.is_active ? "um-status-verified" : "um-status-overdue"}`}>
                        {e.is_active ? "active" : "inactive"}
                      </span>
                    </td>
                  </tr>
                ))}
                {!loading && items.length === 0 && !err && (
                  <tr><td colSpan={8} className="um-muted">No employees match in your jurisdiction.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </Panel>
      </section>
    </>
  );
}
