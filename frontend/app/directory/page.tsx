"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import { Hero, Panel } from "@/components/bits";
import { api } from "@/lib/api";

type Employee = {
  id: string;
  p_no: string;
  full_name: string;
  designation: string;
  designation_display?: string;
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

type PostOption = {
  id: string;
  title: string;
  kind: string;
  org_unit?: string | null;
  org_unit_name?: string | null;
};

const ROLES = [
  ["FACULTY", "Faculty / Staff"],
  ["HOD", "HoD / Chairman / Director"],
  ["PRINCIPAL", "Principal"],
  ["DEAN", "Dean"],
  ["ORIC", "ORIC office access"],
  ["VC", "Vice Chancellor"],
  ["REGISTRAR", "Registrar / HR"],
  ["ADMIN", "System Administrator"],
  ["AUDITOR", "Auditor"],
  ["GRIEVANCE", "Grievance Committee"],
  ["LAB_CLIENT", "Lab Client"],
];

const DESIGNATION_GROUPS = [
  ["Academic", [
    ["LECTURER", "Lecturer"],
    ["ASST_PROF", "Assistant Professor"],
    ["ASSOC_PROF", "Associate Professor"],
    ["PROFESSOR", "Professor"],
  ]],
  ["ORIC / research office", [
    ["DIRECTOR", "Director"],
    ["DEPUTY_DIRECTOR", "Deputy Director"],
    ["ASSIST_DIRECTOR", "Assistant Director"],
    ["MANAGER", "Manager"],
    ["RESEARCH_OFFICER", "Research Officer"],
    ["RESEARCH_ASSOC", "Research Associate"],
    ["RESEARCH_ASST", "Research Assistant"],
    ["COMM_SPECIALIST", "Publication / Communication Specialist"],
  ]],
  ["Administration / directorates", [
    ["REGISTRAR", "Registrar"],
    ["DEPUTY_REGISTRAR", "Deputy Registrar"],
    ["ASSIST_REGISTRAR", "Assistant Registrar"],
    ["TREASURER", "Treasurer"],
    ["CONTROLLER_EXAM", "Controller of Examinations"],
    ["ADMIN_OFFICER", "Administrative Officer"],
    ["ADMIN_ASSISTANT", "Administrative Assistant"],
    ["ACCOUNTANT", "Accountant"],
    ["OFFICE_ASSISTANT", "Office Assistant"],
    ["SUPERINTENDENT", "Office Superintendent"],
    ["DATA_OPERATOR", "Data Entry Operator"],
  ]],
  ["Technical / other staff", [
    ["LAB_ENGINEER", "Lab Engineer"],
    ["TECHNICIAN", "Technician"],
    ["LAB_ASSISTANT", "Lab Assistant"],
    ["OTHER_STAFF", "Other Staff"],
  ]],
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
  authority_post: "",
};

function resultsOf<T>(data: any): T[] {
  return data?.results ?? data ?? [];
}

export default function Directory() {
  const [items, setItems] = useState<Employee[]>([]);
  const [faculties, setFaculties] = useState<OrgOption[]>([]);
  const [units, setUnits] = useState<OrgOption[]>([]);
  const [posts, setPosts] = useState<PostOption[]>([]);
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
      api<any>("/v1/org/posts/?page_size=300").catch(() => []),
    ]).then(([f, u, p]) => {
      const byName = (a: OrgOption, b: OrgOption) => a.name.localeCompare(b.name);
      setFaculties(resultsOf<OrgOption>(f).sort(byName));
      setUnits(resultsOf<OrgOption>(u).sort(byName));
      setPosts(resultsOf<PostOption>(p).sort((a, b) => a.title.localeCompare(b.title)));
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

  const availablePosts = useMemo(() => {
    const kindsByRole: Record<string, string[]> = {
      HOD: ["HOD"],
      PRINCIPAL: ["PRINCIPAL"],
      DEAN: ["DEAN"],
      ORIC: ["ORIC_HEAD"],
      VC: ["VC"],
    };
    const kinds = kindsByRole[form.role] || [];
    return posts.filter((post) => kinds.includes(post.kind));
  }, [posts, form.role]);

  function update(key: string, value: string) {
    setForm((current: any) => {
      const next = { ...current, [key]: value };
      if (key === "faculty") {
        next.org_unit = "";
        next.authority_post = "";
      }
      if (key === "role") {
        next.authority_post = "";
        const unitCode = value === "ORIC" ? "ORIC" : value === "REGISTRAR" ? "REGISTRAR-OFFICE" : value === "ADMIN" ? "ITRCDB" : "";
        const unit = unitCode ? units.find((x) => x.code === unitCode) : null;
        if (unit && !current.org_unit) {
          next.org_unit = unit.id;
          next.faculty = "";
        }
      }
      if (key === "org_unit") {
        next.authority_post = "";
        const selected = units.find((unit) => unit.id === value);
        if (selected?.faculty) next.faculty = selected.faculty;
        if (selected?.code?.startsWith("ORIC") && current.role === "FACULTY") next.role = "ORIC";
      }
      if (key === "authority_post") {
        const selected = posts.find((post) => post.id === value);
        const roleByKind: Record<string, string> = { HOD: "HOD", PRINCIPAL: "PRINCIPAL", DEAN: "DEAN", ORIC_HEAD: "ORIC", VC: "VC" };
        if (selected && roleByKind[selected.kind]) next.role = roleByKind[selected.kind];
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

              <p className="um-muted" style={{ margin: "0 0 12px" }}>
                For an ORIC member choose ORIC office access + the ORIC office or one of its wings, then
                leave leadership as none. For a Professor holding Director ORIC as additional charge, keep the academic
                department as the substantive unit, choose ORIC office access, then select the Director ORIC leadership post.
              </p>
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
                  <label>Access role</label>
                  <select className="um-select" value={form.role} onChange={(e) => update("role", e.target.value)}>
                    {ROLES.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
                  </select>
                </div>
                <div className="um-field">
                  <label>Substantive designation</label>
                  <select className="um-select" value={form.designation} onChange={(e) => update("designation", e.target.value)}>
                    {DESIGNATION_GROUPS.map(([group, options]: any) => (
                      <optgroup key={group} label={group}>
                        {options.map(([value, label]: string[]) => <option key={value} value={value}>{label}</option>)}
                      </optgroup>
                    ))}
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
                <div className="um-field">
                  <label>Leadership / additional charge</label>
                  <select className="um-select" value={form.authority_post} onChange={(e) => update("authority_post", e.target.value)}>
                    <option value="">None — no leadership / additional charge</option>
                    {availablePosts.map((post) => (
                      <option key={post.id} value={post.id}>
                        {post.title}{post.org_unit_name ? ` — ${post.org_unit_name}` : ""}
                      </option>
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
                    {created.authority_post && <div className="um-muted">{created.authority_post.title}</div>}
                  </div>
                  <span style={{ display: "inline-flex", gap: 8 }}>
                    <Link className="um-button um-button-primary um-btn--compact" href={`/admin/employees?employee=${created.id}`}>Complete full profile</Link>
                    <button type="button" className="um-button um-button-secondary um-btn--compact" onClick={copyLogin}>
                      {copied ? "Copied" : "Copy login"}
                    </button>
                  </span>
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
                    <td>{e.designation_display || e.designation}</td>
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
