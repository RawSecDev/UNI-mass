"use client";

import { useEffect, useState } from "react";

import { Hero, Panel } from "@/components/bits";
import { api } from "@/lib/api";

const DESIGNATIONS = ["LECTURER","ASST_PROF","ASSOC_PROF","PROFESSOR","DIRECTOR","DEPUTY_DIRECTOR","ASSIST_DIRECTOR","MANAGER","RESEARCH_OFFICER","RESEARCH_ASSOC","RESEARCH_ASST","COMM_SPECIALIST","REGISTRAR","DEPUTY_REGISTRAR","ASSIST_REGISTRAR","TREASURER","CONTROLLER_EXAM","ADMIN_OFFICER","ADMIN_ASSISTANT","ACCOUNTANT","OFFICE_ASSISTANT","SUPERINTENDENT","DATA_OPERATOR","LAB_ENGINEER","TECHNICIAN","LAB_ASSISTANT","OTHER_STAFF"];
const APPOINTMENTS = ["BPS_REGULAR","BPS_PROBATION","TENURED","TTS"];
const TEXT_FIELDS: [string,string][] = [
 ["full_name","Full name"],["official_email","Official email"],["personal_email","Personal email"],["cell","Cell"],
 ["cnic","CNIC"],["ntn","NTN"],["vpf_no","VPF number"],["ecr_no","ECR number"],["father_name","Father's name"],["domicile","Domicile"],["nationality","Nationality"],
 ["postal_address","Postal address"],["bank_name","Bank name"],["bank_branch","Bank branch"],["bank_account","Bank account"],
 ["orcid","ORCID"],["google_scholar_id","Google Scholar ID"],["scopus_id","Scopus ID"],["wos_researcher_id","WoS ResearcherID"],
];
const DATE_FIELDS: [string,string][] = [
 ["date_of_birth","Date of birth"],["date_of_joining","Date of joining"],["retirement_or_contract_expiry","Retirement / contract expiry"],
 ["entry_current_designation","Entered current designation"],["confirmation_date","Confirmation date"],
];
const NULLABLE = new Set([...DATE_FIELDS.map(([k]) => k),"retirement_or_contract_expiry","entry_current_designation","confirmation_date","date_of_birth","date_of_joining","bps_grade"]);

function rows<T>(d:any):T[] { return d?.results ?? d ?? []; }
function clean(form:any) {
  const out:any = {};
  [...TEXT_FIELDS.map(([k]) => k),...DATE_FIELDS.map(([k]) => k),"designation","appointment_type","bps_grade","gender","marital_status","tenured","is_active"].forEach((k) => {
    let v = form[k];
    if (v === "" && NULLABLE.has(k)) v = null;
    if (k === "bps_grade" && v !== null && v !== "") v = Number(v);
    out[k] = v;
  });
  return out;
}

export default function AdminEmployees() {
  const [allowed,setAllowed] = useState<boolean|null>(null);
  const [items,setItems] = useState<any[]>([]);
  const [requests,setRequests] = useState<any[]>([]);
  const [selected,setSelected] = useState<any>(null);
  const [form,setForm] = useState<any>(null);
  const [q,setQ] = useState("");
  const [msg,setMsg] = useState("");
  const [saving,setSaving] = useState(false);

  async function loadList(search="") {
    const d = await api<any>(`/v1/people/employees/?page_size=100${search ? `&search=${encodeURIComponent(search)}` : ""}`);
    setItems(rows(d));
  }
  async function loadRequests() {
    const d = await api<any>("/v1/people/change-requests/?pending=1&page_size=100");
    setRequests(rows(d));
  }
  async function openEmployee(id:string) {
    const e = await api<any>(`/v1/people/employees/${id}/`);
    setSelected(e); setForm({ ...e });
  }
  useEffect(() => {
    api<any>("/v1/accounts/me").then((u) => {
      const rs = (u.roles ?? []).map((r:any) => r.role ?? r);
      const ok = rs.includes("ADMIN") || rs.includes("REGISTRAR");
      setAllowed(ok);
      if (ok) {
        loadList().catch((e)=>setMsg(e.message)); loadRequests().catch(()=>{});
        const initial = new URLSearchParams(window.location.search).get("employee");
        if (initial) openEmployee(initial).catch(()=>{});
      }
    }).catch(()=>setAllowed(false));
  }, []);

  async function save() {
    if (!selected || !form) return;
    setSaving(true); setMsg("");
    try {
      await api(`/v1/people/employees/${selected.id}/`, { method:"PATCH", body: JSON.stringify(clean(form)) });
      setMsg("Employee master profile saved.");
      await openEmployee(selected.id); await loadList(q);
    } catch(e:any) { setMsg(e.message); }
    setSaving(false);
  }
  async function decide(id:string, approve:boolean) {
    setMsg("");
    try {
      await api(`/v1/people/change-requests/${id}/decide/`, { method:"POST", body: JSON.stringify({ approve }) });
      setMsg(approve ? "Change approved and applied." : "Change rejected.");
      await loadRequests(); if (selected) await openEmployee(selected.id);
    } catch(e:any) { setMsg(e.message); }
  }
  async function lifecycle(kind:string,id:string,action:string) {
    const note = action === "verify" ? "" : window.prompt("Note for employee", "") ?? "";
    try {
      await api(`/v1/people/profile-records/${kind}/${id}/`, { method:"POST", body: JSON.stringify({ action, note }) });
      if (selected) await openEmployee(selected.id);
    } catch(e:any) { setMsg(e.message); }
  }
  function field(key:string,label:string,type="text") {
    return <div className="um-field" key={key}><label>{label}</label><input className="um-input" type={type} value={form?.[key] ?? ""} onChange={(e)=>setForm({...form,[key]:e.target.value})}/></div>;
  }
  function recordRows(kind:"qualifications"|"experiences") {
    const rows = selected?.[kind] ?? [];
    return rows.map((r:any) => <div key={`${kind}-${r.id}`} className="um-row" style={{display:"flex",gap:8,alignItems:"center",marginBottom:7}}>
      <span style={{flex:1}}>{kind === "qualifications" ? `${r.degree} — ${r.institute || "institute missing"}` : `${r.post} — ${r.organization}`}</span>
      <span className="um-status">{r.status || "DRAFT"}</span>
      <button className="um-button um-button-accent um-btn--compact" onClick={()=>lifecycle(kind,r.id,"verify")}>Verify</button>
      <button className="um-button um-button-secondary um-btn--compact" onClick={()=>lifecycle(kind,r.id,"query")}>Query</button>
      <button className="um-button um-button-secondary um-btn--compact" onClick={()=>lifecycle(kind,r.id,"reject")}>Reject</button>
    </div>);
  }

  if (allowed === false) return <><Hero compact eyebrow="People administration" title="Employees" lede="Restricted"/><section className="um-section"><Panel title="Access restricted" padded><p>Only university ADMIN and Registrar/HR users can manage employee master profiles.</p></Panel></section></>;
  return <>
    <Hero compact eyebrow="People administration" title="Employees & master profiles" lede="Search staff, complete official bio data, verify profile rows, and decide employee change requests."/>
    <section className="um-section">
      {msg && <p className="um-status" style={{marginBottom:12}}>{msg}</p>}
      <div className="um-grid um-grid-2">
        <Panel title={`Employee search (${items.length})`} badge={<span className="um-status">HR master records</span>}>
          <div style={{padding:14}}>
            <div style={{display:"flex",gap:8,marginBottom:12}}><input className="um-input" placeholder="Name, P.No or email…" value={q} onChange={(e)=>setQ(e.target.value)}/><button className="um-button um-button-primary" onClick={()=>loadList(q)}>Search</button></div>
            <div style={{maxHeight:520,overflow:"auto"}}>{items.map((e)=> <button key={e.id} type="button" onClick={()=>openEmployee(e.id)} style={{display:"block",width:"100%",textAlign:"left",padding:"9px 4px",borderBottom:"1px solid var(--um-border)",background:"none",color:"inherit",borderLeft:0,borderRight:0,borderTop:0,cursor:"pointer"}}><strong>{e.full_name}</strong> <span className="um-muted um-mono">{e.p_no}</span><br/><span className="um-muted">{e.designation_display || e.designation} · {e.org_unit_name || "unassigned"}</span></button>)}</div>
          </div>
        </Panel>
        <Panel title={selected ? `Edit: ${selected.full_name}` : "Select an employee"} badge={<span className="um-status">master bio</span>} padded>
          {!form && <p className="um-muted">Choose an employee to complete the official profile.</p>}
          {form && <>
            <div className="um-grid um-grid-2">
              <div className="um-field"><label>Designation</label><select className="um-input" value={form.designation ?? ""} onChange={(e)=>setForm({...form,designation:e.target.value})}>{DESIGNATIONS.map((x)=><option key={x} value={x}>{x.replaceAll("_"," ")}</option>)}</select></div>
              <div className="um-field"><label>Appointment</label><select className="um-input" value={form.appointment_type ?? ""} onChange={(e)=>setForm({...form,appointment_type:e.target.value})}>{APPOINTMENTS.map((x)=><option key={x} value={x}>{x.replaceAll("_"," ")}</option>)}</select></div>
              <div className="um-field"><label>BPS grade</label><input className="um-input" type="number" value={form.bps_grade ?? ""} onChange={(e)=>setForm({...form,bps_grade:e.target.value})}/></div>
              <div className="um-field"><label>Gender</label><select className="um-input" value={form.gender ?? ""} onChange={(e)=>setForm({...form,gender:e.target.value})}><option value="">—</option><option value="MALE">Male</option><option value="FEMALE">Female</option><option value="OTHER">Other</option></select></div>
              <div className="um-field"><label>Marital status</label><select className="um-input" value={form.marital_status ?? ""} onChange={(e)=>setForm({...form,marital_status:e.target.value})}><option value="">—</option><option value="SINGLE">Single</option><option value="MARRIED">Married</option></select></div>
              <div className="um-field"><label>Status</label><select className="um-input" value={String(form.is_active)} onChange={(e)=>setForm({...form,is_active:e.target.value === "true"})}><option value="true">Active</option><option value="false">Inactive</option></select></div>
              {TEXT_FIELDS.map(([k,l])=>field(k,l))}
              {DATE_FIELDS.map(([k,l])=>field(k,l,"date"))}
            </div>
            <label style={{display:"flex",gap:8,alignItems:"center",margin:"8px 0"}}><input type="checkbox" checked={!!form.tenured} onChange={(e)=>setForm({...form,tenured:e.target.checked})}/> Tenured</label>
            <button className="um-button um-button-primary" disabled={saving} onClick={save}>{saving?"Saving…":"Save master profile"}</button>
          </>}
        </Panel>
      </div>
      {selected && <div className="um-grid um-grid-2" style={{marginTop:14}}>
        <Panel title="Qualification verification" padded>{recordRows("qualifications")}<p className="um-muted">{(selected.qualifications ?? []).length ? "" : "No qualification rows yet."}</p></Panel>
        <Panel title="Experience verification" padded>{recordRows("experiences")}<p className="um-muted">{(selected.experiences ?? []).length ? "" : "No experience rows yet."}</p></Panel>
      </div>}
      <div id="change-requests" style={{marginTop:14}}>
        <Panel title={`Pending profile-change requests (${requests.length})`} badge={<span className="um-status">HR decision queue</span>}>
          <div className="um-table-wrap"><table className="um-table"><thead><tr><th>Employee</th><th>Field</th><th>Old</th><th>Requested</th><th>Reason</th><th>Decision</th></tr></thead><tbody>
            {requests.map((r)=><tr key={r.id}><td>{r.employee_name}<br/><span className="um-muted um-mono">{r.employee_p_no}</span></td><td>{r.field}</td><td>{r.old_value || "—"}</td><td>{r.new_value}</td><td>{r.reason || "—"}</td><td><button className="um-button um-button-accent um-btn--compact" onClick={()=>decide(r.id,true)}>Approve</button> <button className="um-button um-button-secondary um-btn--compact" onClick={()=>decide(r.id,false)}>Reject</button></td></tr>)}
            {!requests.length && <tr><td colSpan={6} className="um-muted">No pending requests.</td></tr>}
          </tbody></table></div>
        </Panel>
      </div>
    </section>
  </>;
}
