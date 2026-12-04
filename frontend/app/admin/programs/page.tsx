"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { api } from "@/lib/api";

const input = { width: "100%" } as const;

export default function AcademicStructurePage() {
  const [tab, setTab] = useState("programs");
  const [units, setUnits] = useState<any[]>([]);
  const [programs, setPrograms] = useState<any[]>([]);
  const [courses, setCourses] = useState<any[]>([]);
  const [plos, setPlos] = useState<any[]>([]);
  const [enrollments, setEnrollments] = useState<any[]>([]);
  const [assessments, setAssessments] = useState<any[]>([]);
  const [ttsRules, setTtsRules] = useState<any[]>([]);
  const [ttsForm, setTtsForm] = useState<any>({ designation: "ASST_PROF", version: "HEC-TTS-v2", active: true });
  const [selectedSa, setSelectedSa] = useState<any>(null);
  const [criteria, setCriteria] = useState<any[]>([]);
  const [actions, setActions] = useState<any[]>([]);
  const [criterionForm, setCriterionForm] = useState<any>({ standard_number: 1, rating: "satisfactory" });
  const [actionForm, setActionForm] = useState<any>({ status: "OPEN" });
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");
  const [programForm, setProgramForm] = useState<any>({ level: "BS", is_active: true });
  const [courseForm, setCourseForm] = useState<any>({ level: "BS", credit_hours: 3, is_active: true });
  const [ploForm, setPloForm] = useState<any>({ is_active: true });
  const [enrollForm, setEnrollForm] = useState<any>({ term: "ANNUAL", year: new Date().getFullYear() });
  const [saForm, setSaForm] = useState<any>({});

  async function load() {
    const [u, p, c, pl, en, sa, tr] = await Promise.all([
      api<any>("/v1/org/units?page_size=200").catch(() => ({ results: [] })),
      api<any>("/v1/org/programs?page_size=200").catch(() => ({ results: [] })),
      api<any>("/v1/org/courses?page_size=200").catch(() => ({ results: [] })),
      api<any>("/v1/org/plos?page_size=200").catch(() => ({ results: [] })),
      api<any>("/v1/org/enrollments?page_size=200").catch(() => ({ results: [] })),
      api<any>("/v1/org/self-assessments?page_size=100").catch(() => ({ results: [] })),
      api<any>("/v1/org/tts-rules?page_size=100").catch(() => ({ results: [] })),
    ]);
    setUnits(u.results ?? []); setPrograms(p.results ?? []); setCourses(c.results ?? []);
    setPlos(pl.results ?? []); setEnrollments(en.results ?? []); setAssessments(sa.results ?? []); setTtsRules(tr.results ?? []);
  }
  useEffect(() => { load().catch((e) => setErr(e.message)); }, []);

  async function loadAssessmentDetail(sa: any) {
    setSelectedSa(sa); setCriteria([]); setActions([]);
    const [c, a] = await Promise.all([
      api<any>(`/v1/org/assessment-criteria?assessment=${sa.id}&page_size=20`).catch(() => ({ results: [] })),
      api<any>(`/v1/org/corrective-actions?assessment=${sa.id}&page_size=100`).catch(() => ({ results: [] })),
    ]);
    setCriteria(c.results ?? []); setActions(a.results ?? []);
  }

  async function createAssessmentDetail(path: string, body: any, reset: () => void) {
    if (!selectedSa) return;
    setErr(""); setMsg("");
    try {
      await api(`/v1/org/${path}`, { method: "POST", body: JSON.stringify({ ...body, assessment: selectedSa.id }) });
      reset(); setMsg("Saved."); await loadAssessmentDetail(selectedSa);
    } catch (e: any) { setErr(e.message); }
  }


  async function create(path: string, body: any, reset: () => void) {
    setErr(""); setMsg("");
    try {
      await api(`/v1/org/${path}`, { method: "POST", body: JSON.stringify(body) });
      reset(); setMsg("Saved."); await load();
    } catch (e: any) { setErr(e.message); }
  }

  const programOptions = programs.map((p) => <option key={p.id} value={p.id}>{p.name} ({p.code})</option>);
  const unitOptions = units.map((u) => <option key={u.id} value={u.id}>{u.name} ({u.code})</option>);

  return (
    <div className="um-page">
      <div className="um-pagehead">
        <div>
          <h1 className="um-h1">Academic structure</h1>
          <p className="um-sub">Programs, canonical courses, PLOs, enrollment counts and QEC self-assessment cycles — the institutional layer reports depend on.</p>
        </div>
        <Link className="um-btn" href="/admin">← Admin</Link>
      </div>
      {msg && <div className="um-card" style={{ borderColor: "var(--um-ok)", color: "var(--um-ok)" }}>{msg}</div>}
      {err && <div className="um-card" style={{ borderColor: "var(--um-danger)", color: "var(--um-danger)" }}>{err}</div>}

      <div className="um-tabs">
        {[["programs", "Programs"], ["courses", "Courses"], ["plos", "PLOs"], ["enrollment", "Enrollment"], ["qec", "QEC assessments"], ["tts", "TTS rules"]].map(([k, label]) => (
          <button key={k} className={`um-tab${tab === k ? " um-active" : ""}`} onClick={() => setTab(k)}>{label}</button>
        ))}
      </div>

      {tab === "programs" && (
        <div className="um-grid um-grid-2">
          <div className="um-card">
            <h3 className="um-h3">New program</h3>
            <div className="um-field"><label>Department/unit</label><select style={input} className="um-input" value={programForm.org_unit ?? ""} onChange={(e) => setProgramForm({ ...programForm, org_unit: e.target.value })}><option value="">—</option>{unitOptions}</select></div>
            <div className="um-field"><label>Name</label><input style={input} className="um-input" value={programForm.name ?? ""} onChange={(e) => setProgramForm({ ...programForm, name: e.target.value })} /></div>
            <div className="um-field"><label>Code</label><input style={input} className="um-input" value={programForm.code ?? ""} onChange={(e) => setProgramForm({ ...programForm, code: e.target.value })} /></div>
            <div className="um-field"><label>Level</label><select style={input} className="um-input" value={programForm.level} onChange={(e) => setProgramForm({ ...programForm, level: e.target.value })}><option value="BS">BS</option><option value="MS">MS/MPhil</option><option value="PHD">PhD</option><option value="DIPLOMA">Diploma</option></select></div>
            <div className="um-field"><label>Mission</label><textarea className="um-input" rows={3} value={programForm.mission ?? ""} onChange={(e) => setProgramForm({ ...programForm, mission: e.target.value })} /></div>
            <div className="um-field"><label>Objectives</label><textarea className="um-input" rows={3} value={programForm.objectives ?? ""} onChange={(e) => setProgramForm({ ...programForm, objectives: e.target.value })} /></div>
            <button className="um-btn um-btn-primary" onClick={() => create("programs", programForm, () => setProgramForm({ level: "BS", is_active: true }))}>Save program</button>
          </div>
          <div className="um-card"><h3 className="um-h3">Programs</h3><table className="um-table"><thead><tr><th>Name</th><th>Code</th><th>Level</th><th>Unit</th></tr></thead><tbody>{programs.map((p) => <tr key={p.id}><td>{p.name}</td><td>{p.code}</td><td>{p.level}</td><td>{p.org_unit_name}</td></tr>)}</tbody></table></div>
        </div>
      )}

      {tab === "courses" && (
        <div className="um-grid um-grid-2">
          <div className="um-card"><h3 className="um-h3">New course</h3>
            <div className="um-field"><label>Program</label><select style={input} className="um-input" value={courseForm.program ?? ""} onChange={(e) => setCourseForm({ ...courseForm, program: e.target.value || null })}><option value="">Unassigned/shared</option>{programOptions}</select></div>
            <div className="um-field"><label>Code</label><input className="um-input" value={courseForm.code ?? ""} onChange={(e) => setCourseForm({ ...courseForm, code: e.target.value })} /></div>
            <div className="um-field"><label>Title</label><input className="um-input" value={courseForm.title ?? ""} onChange={(e) => setCourseForm({ ...courseForm, title: e.target.value })} /></div>
            <div className="um-field"><label>Credit hours</label><input className="um-input" type="number" value={courseForm.credit_hours ?? 3} onChange={(e) => setCourseForm({ ...courseForm, credit_hours: Number(e.target.value) })} /></div>
            <button className="um-btn um-btn-primary" onClick={() => create("courses", courseForm, () => setCourseForm({ level: "BS", credit_hours: 3, is_active: true }))}>Save course</button>
          </div>
          <div className="um-card"><h3 className="um-h3">Courses</h3><table className="um-table"><thead><tr><th>Code</th><th>Title</th><th>Program</th><th>CH</th></tr></thead><tbody>{courses.map((c) => <tr key={c.id}><td>{c.code}</td><td>{c.title}</td><td>{c.program_name || "—"}</td><td>{c.credit_hours}</td></tr>)}</tbody></table></div>
        </div>
      )}

      {tab === "plos" && (
        <div className="um-grid um-grid-2">
          <div className="um-card"><h3 className="um-h3">New PLO</h3>
            <div className="um-field"><label>Program</label><select className="um-input" value={ploForm.program ?? ""} onChange={(e) => setPloForm({ ...ploForm, program: e.target.value })}><option value="">—</option>{programOptions}</select></div>
            <div className="um-field"><label>Code</label><input className="um-input" value={ploForm.code ?? ""} onChange={(e) => setPloForm({ ...ploForm, code: e.target.value })} /></div>
            <div className="um-field"><label>Version</label><input className="um-input" value={ploForm.version ?? ""} onChange={(e) => setPloForm({ ...ploForm, version: e.target.value })} /></div>
            <div className="um-field"><label>Description</label><textarea className="um-input" rows={4} value={ploForm.description ?? ""} onChange={(e) => setPloForm({ ...ploForm, description: e.target.value })} /></div>
            <button className="um-btn um-btn-primary" onClick={() => create("plos", ploForm, () => setPloForm({ is_active: true }))}>Save PLO</button>
          </div>
          <div className="um-card"><h3 className="um-h3">Program learning outcomes</h3><table className="um-table"><thead><tr><th>Program</th><th>Code</th><th>Description</th></tr></thead><tbody>{plos.map((p) => <tr key={p.id}><td>{p.program_name}</td><td>{p.code}</td><td>{p.description}</td></tr>)}</tbody></table></div>
        </div>
      )}

      {tab === "enrollment" && (
        <div className="um-grid um-grid-2">
          <div className="um-card"><h3 className="um-h3">New enrollment count</h3>
            <div className="um-field"><label>Program</label><select className="um-input" value={enrollForm.program ?? ""} onChange={(e) => setEnrollForm({ ...enrollForm, program: e.target.value })}><option value="">—</option>{programOptions}</select></div>
            <div className="um-field"><label>Year</label><input className="um-input" type="number" value={enrollForm.year} onChange={(e) => setEnrollForm({ ...enrollForm, year: Number(e.target.value) })} /></div>
            <div className="um-field"><label>Term</label><select className="um-input" value={enrollForm.term} onChange={(e) => setEnrollForm({ ...enrollForm, term: e.target.value })}><option>ANNUAL</option><option>SPRING</option><option>FALL</option><option>SUMMER</option></select></div>
            {["enrolled", "passed_out", "male", "female", "phd_enrolled", "ms_enrolled"].map((f) => <div className="um-field" key={f}><label>{f.replace(/_/g, " ")}</label><input className="um-input" type="number" value={enrollForm[f] ?? 0} onChange={(e) => setEnrollForm({ ...enrollForm, [f]: Number(e.target.value) })} /></div>)}
            <button className="um-btn um-btn-primary" onClick={() => create("enrollments", enrollForm, () => setEnrollForm({ term: "ANNUAL", year: new Date().getFullYear() }))}>Save enrollment</button>
          </div>
          <div className="um-card"><h3 className="um-h3">Enrollment register</h3><table className="um-table"><thead><tr><th>Program</th><th>Year/term</th><th>Enrolled</th><th>Passout</th></tr></thead><tbody>{enrollments.map((x) => <tr key={x.id}><td>{x.program_name}</td><td>{x.year} {x.term}</td><td>{x.enrolled}</td><td>{x.passed_out}</td></tr>)}</tbody></table></div>
        </div>
      )}

      {tab === "qec" && (
        <div className="um-grid um-grid-2">
          <div className="um-card"><h3 className="um-h3">New self-assessment</h3>
            <div className="um-field"><label>Program</label><select className="um-input" value={saForm.program ?? ""} onChange={(e) => setSaForm({ ...saForm, program: e.target.value })}><option value="">—</option>{programOptions}</select></div>
            <div className="um-field"><label>Period from</label><input className="um-input" type="date" value={saForm.period_from ?? ""} onChange={(e) => setSaForm({ ...saForm, period_from: e.target.value })} /></div>
            <div className="um-field"><label>Period to</label><input className="um-input" type="date" value={saForm.period_to ?? ""} onChange={(e) => setSaForm({ ...saForm, period_to: e.target.value })} /></div>
            <div className="um-field"><label>Program team</label><textarea className="um-input" rows={3} value={saForm.program_team ?? ""} onChange={(e) => setSaForm({ ...saForm, program_team: e.target.value })} /></div>
            <div className="um-field"><label>Assessment team</label><textarea className="um-input" rows={3} value={saForm.assessment_team ?? ""} onChange={(e) => setSaForm({ ...saForm, assessment_team: e.target.value })} /></div>
            <button className="um-btn um-btn-primary" onClick={() => create("self-assessments", saForm, () => setSaForm({}))}>Create assessment</button>
          </div>
          <div className="um-card"><h3 className="um-h3">QEC self-assessments</h3><table className="um-table"><thead><tr><th>Program</th><th>Period</th><th>Status</th><th></th></tr></thead><tbody>{assessments.map((x) => <tr key={x.id}><td>{x.program_name}</td><td>{x.period_from} → {x.period_to}</td><td>{x.status}</td><td><button className="um-btn" onClick={() => loadAssessmentDetail(x)}>Open</button></td></tr>)}</tbody></table></div>
        </div>
      )}

      {tab === "tts" && (
        <div className="um-grid um-grid-2">
          <div className="um-card">
            <h3 className="um-h3">New TTS eligibility rule</h3>
            <div className="um-grid um-grid-2">
              <div className="um-field"><label>Designation</label><select className="um-input" value={ttsForm.designation} onChange={(e) => setTtsForm({ ...ttsForm, designation: e.target.value })}><option value="LECTURER">Lecturer</option><option value="ASST_PROF">Assistant Professor</option><option value="ASSOC_PROF">Associate Professor</option><option value="PROFESSOR">Professor</option></select></div>
              <div className="um-field"><label>Version</label><input className="um-input" value={ttsForm.version ?? ""} onChange={(e) => setTtsForm({ ...ttsForm, version: e.target.value })} /></div>
            </div>
            <div className="um-field"><label>Discipline (blank = default)</label><input className="um-input" value={ttsForm.discipline ?? ""} onChange={(e) => setTtsForm({ ...ttsForm, discipline: e.target.value })} /></div>
            {[
              ["min_hec_publications", "Minimum HEC publications"], ["min_last5_publications", "Minimum last-5-years publications"],
              ["min_post_phd_years", "Minimum post-PhD years"], ["min_postdoc_months", "Minimum postdoc months"],
              ["min_phd_produced", "Minimum PhD produced"], ["min_ms_produced", "Minimum MS produced"],
            ].map(([f, label]) => <div className="um-field" key={f}><label>{label}</label><input className="um-input" type="number" step="any" value={ttsForm[f] ?? 0} onChange={(e) => setTtsForm({ ...ttsForm, [f]: Number(e.target.value) })} /></div>)}
            <div className="um-field"><label>Notes</label><textarea className="um-input" rows={3} value={ttsForm.notes ?? ""} onChange={(e) => setTtsForm({ ...ttsForm, notes: e.target.value })} /></div>
            <button className="um-btn um-btn-primary" onClick={() => create("tts-rules", ttsForm, () => setTtsForm({ designation: "ASST_PROF", version: "HEC-TTS-v2", active: true }))}>Save rule</button>
          </div>
          <div className="um-card">
            <h3 className="um-h3">Configured rules</h3>
            <table className="um-table"><thead><tr><th>Designation</th><th>Scope</th><th>Minimums</th><th>Version</th></tr></thead><tbody>{ttsRules.map((r) => <tr key={r.id}><td>{r.designation}</td><td>{r.discipline || "default"}</td><td>{r.min_hec_publications} pubs · {r.min_last5_publications}/5y · {r.min_post_phd_years}y · {r.min_phd_produced} PhD · {r.min_ms_produced} MS</td><td>{r.version}</td></tr>)}</tbody></table>
          </div>
        </div>
      )}

      {tab === "qec" && selectedSa && (
        <div className="um-grid um-grid-2" style={{ marginTop: 12 }}>
          <div className="um-card">
            <h3 className="um-h3">PREE criteria — {selectedSa.program_name}</h3>
            <div className="um-grid um-grid-2">
              <div className="um-field"><label>Standard #</label><input className="um-input" type="number" min={1} max={8} value={criterionForm.standard_number} onChange={(e) => setCriterionForm({ ...criterionForm, standard_number: Number(e.target.value) })} /></div>
              <div className="um-field"><label>Rating</label><select className="um-input" value={criterionForm.rating} onChange={(e) => setCriterionForm({ ...criterionForm, rating: e.target.value })}><option value="strong">Strong</option><option value="satisfactory">Satisfactory</option><option value="weak">Weak</option></select></div>
            </div>
            <div className="um-field"><label>Strengths</label><textarea className="um-input" rows={2} value={criterionForm.strengths ?? ""} onChange={(e) => setCriterionForm({ ...criterionForm, strengths: e.target.value })} /></div>
            <div className="um-field"><label>Weaknesses</label><textarea className="um-input" rows={2} value={criterionForm.weaknesses ?? ""} onChange={(e) => setCriterionForm({ ...criterionForm, weaknesses: e.target.value })} /></div>
            <div className="um-field"><label>Evidence summary</label><textarea className="um-input" rows={2} value={criterionForm.evidence_summary ?? ""} onChange={(e) => setCriterionForm({ ...criterionForm, evidence_summary: e.target.value })} /></div>
            <button className="um-btn um-btn-primary" onClick={() => createAssessmentDetail("assessment-criteria", criterionForm, () => setCriterionForm({ standard_number: 1, rating: "satisfactory" }))}>Save criterion</button>
            <table className="um-table" style={{ marginTop: 12 }}><thead><tr><th>#</th><th>Rating</th><th>Weakness</th></tr></thead><tbody>{criteria.map((c) => <tr key={c.id}><td>{c.standard_number}</td><td>{c.rating}</td><td>{c.weaknesses}</td></tr>)}</tbody></table>
          </div>
          <div className="um-card">
            <h3 className="um-h3">Corrective actions</h3>
            <div className="um-field"><label>Action</label><textarea className="um-input" rows={2} value={actionForm.action ?? ""} onChange={(e) => setActionForm({ ...actionForm, action: e.target.value })} /></div>
            <div className="um-grid um-grid-3">
              <div className="um-field"><label>Owner</label><input className="um-input" value={actionForm.owner_name ?? ""} onChange={(e) => setActionForm({ ...actionForm, owner_name: e.target.value })} /></div>
              <div className="um-field"><label>Due</label><input className="um-input" type="date" value={actionForm.due_date ?? ""} onChange={(e) => setActionForm({ ...actionForm, due_date: e.target.value || null })} /></div>
              <div className="um-field"><label>Status</label><select className="um-input" value={actionForm.status} onChange={(e) => setActionForm({ ...actionForm, status: e.target.value })}><option>OPEN</option><option>IN_PROGRESS</option><option>DONE</option><option>BLOCKED</option></select></div>
            </div>
            <div className="um-field"><label>Implementation note</label><textarea className="um-input" rows={2} value={actionForm.implementation_note ?? ""} onChange={(e) => setActionForm({ ...actionForm, implementation_note: e.target.value })} /></div>
            <div className="um-field"><label>Closure evidence URL</label><input className="um-input" value={actionForm.closure_evidence_url ?? ""} onChange={(e) => setActionForm({ ...actionForm, closure_evidence_url: e.target.value })} /></div>
            <button className="um-btn um-btn-primary" onClick={() => createAssessmentDetail("corrective-actions", actionForm, () => setActionForm({ status: "OPEN" }))}>Save action</button>
            <table className="um-table" style={{ marginTop: 12 }}><thead><tr><th>Action</th><th>Owner</th><th>Status</th><th>Due</th></tr></thead><tbody>{actions.map((a) => <tr key={a.id}><td>{a.action}</td><td>{a.owner_name}</td><td>{a.status}</td><td>{a.due_date || "—"}</td></tr>)}</tbody></table>
          </div>
        </div>
      )}
    </div>
  );
}
