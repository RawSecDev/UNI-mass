"use client";

import { useEffect, useMemo, useState } from "react";

import { api, downloadApi } from "@/lib/api";

type Staff = {
  id: string; full_name: string; p_no: string; designation: string; department: string;
  records: number; verified: number;
};

const REPORT_TYPES = [
  { key: "SAR", label: "SAR", enabled: true },
  { key: "HEC", label: "HEC HES", enabled: true },
  { key: "QEC", label: "QEC", enabled: true },
  { key: "TTS", label: "TTS", enabled: true },
  { key: "PREE", label: "PREE", enabled: true },
  { key: "RIPE", label: "RIPE/IPER", enabled: true },
  { key: "PEC", label: "PEC", enabled: false },
];

export default function ReportsPage() {
  const [tenants, setTenants] = useState<any[]>([]);
  const [tenantId, setTenantId] = useState("");
  const [reportType, setReportType] = useState("SAR");
  const [cycles, setCycles] = useState<any[]>([]);
  const [cycleId, setCycleId] = useState("");
  const [tplInfo, setTplInfo] = useState("");
  const [staff, setStaff] = useState<Staff[]>([]);
  const [sars, setSars] = useState<any[]>([]);
  const [schedules, setSchedules] = useState<any[]>([]);
  const [runAt, setRunAt] = useState("");
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState("");

  // tenant list on load
  useEffect(() => {
    api<any>("/v1/platform/tenants/").then((r) => {
      setTenants(r.results);
      if (r.results.length && !tenantId) setTenantId(r.results[0].id);
    }).catch((e) => setErr(e.message));
  }, []);

  // when tenant changes: load cycles, template info, staff, existing SARs
  useEffect(() => {
    if (!tenantId) return;
    api<any>(`/v1/platform/reports/templates/?tenant=${tenantId}`).then((r) => {
      const b = r.results[0];
      setCycles(b?.cycles ?? []);
      setCycleId(b?.cycles?.[0]?.id ?? "");
      const t = b?.templates?.[0];
      setTplInfo(t ? `${t.name} v${t.version} — ${t.sections} sections · ${t.parameters} parameters` : "");
    }).catch(() => {});
    api<any>(`/v1/platform/staff/?tenant=${tenantId}`).then((r) => setStaff(r.results)).catch(() => {});
    api<any>(`/v1/platform/reports/schedules/?tenant=${tenantId}`).then((r) => setSchedules(r.results)).catch(() => {});
  }, [tenantId]);

  useEffect(() => {
    if (!tenantId) return;
    const qs = new URLSearchParams({ tenant: tenantId });
    if (cycleId) qs.set("cycle", cycleId);
    api<any>(`/v1/platform/reports/sars/?${qs}`).then((r) => setSars(r.results)).catch(() => {});
  }, [tenantId, cycleId, msg]);

  const sarByEmp = useMemo(() => {
    const m: Record<string, any> = {};
    for (const s of sars) m[s.employee_id] = s;
    return m;
  }, [sars]);

  const generate = async (empId?: string) => {
    if (!cycleId) { setErr("Pick a cycle first."); return; }
    setBusy(empId ?? "all"); setErr(""); setMsg("");
    try {
      const r = await api<any>("/v1/platform/reports/generate/", {
        method: "POST",
        body: JSON.stringify({ tenant_id: tenantId, cycle_id: cycleId, employee_id: empId ?? null }),
      });
      setMsg(empId
        ? `${r.created + r.rescored} report generated/scored.`
        : `${r.tenant} · ${r.cycle}: ${r.created} created, ${r.rescored} rescored${r.errors ? `, ${r.errors} errors` : ""}.`);
    } catch (ex: any) { setErr(ex.message); } finally { setBusy(""); }
  };

  const tenant = tenants.find((t) => t.id === tenantId);
  const covered = staff.filter((s) => sarByEmp[s.id]).length;

  return (
    <div className="um-page">
      <div className="um-pagehead">
        <div>
          <h1 className="um-h1">Reports</h1>
          <p className="um-sub">Pick a university, pick the report — every staff member row-by-row, generated from their verified pool.</p>
        </div>
      </div>

      {err && <div className="um-card" style={{ borderColor: "var(--um-danger)", color: "var(--um-danger)" }}>{err}</div>}
      {msg && <div className="um-card" style={{ borderColor: "var(--um-ok)", color: "var(--um-ok)" }}>{msg}</div>}

      {/* step 1: university */}
      <div className="um-card" style={{ display: "flex", gap: 14, alignItems: "center", flexWrap: "wrap" }}>
        <label className="um-gadget-label">University</label>
        <select className="um-input" style={{ minWidth: 280 }} value={tenantId} onChange={(e) => setTenantId(e.target.value)}>
          {tenants.map((t) => <option key={t.id} value={t.id}>{t.name}</option>)}
        </select>

        {/* step 2: report type tabs */}
        <div className="um-tabs" style={{ margin: 0 }}>
          {REPORT_TYPES.map((rt) => (
            <button key={rt.key}
              className={`um-tab${reportType === rt.key ? " um-active" : ""}`}
              disabled={!rt.enabled}
              title={rt.enabled ? "" : "Template lands in a later phase"}
              style={!rt.enabled ? { opacity: 0.45, cursor: "not-allowed" } : undefined}
              onClick={() => setReportType(rt.key)}>
              {rt.label}{!rt.enabled ? " · soon" : ""}
            </button>
          ))}
        </div>

        {reportType === "SAR" && (
          <>
            <select className="um-input" style={{ maxWidth: 200 }} value={cycleId} onChange={(e) => setCycleId(e.target.value)}>
              {!cycles.length && <option value="">No cycles</option>}
              {cycles.map((c: any) => <option key={c.id} value={c.id}>{c.name}</option>)}
            </select>
            <button className="um-btn um-btn-primary" disabled={busy === "all" || !cycleId} onClick={() => generate()}>
              {busy === "all" ? "Generating…" : "Generate for all staff"}
            </button>
            <input className="um-input" type="datetime-local" value={runAt} onChange={(e) => setRunAt(e.target.value)} title="Schedule publication" />
            <button className="um-btn" disabled={!runAt || !cycleId} onClick={async () => {
              setErr("");
              try {
                await api("/v1/platform/reports/schedules/", { method: "POST", body: JSON.stringify({ tenant_id: tenantId, cycle_id: cycleId, run_at: runAt }) });
                const r = await api<any>(`/v1/platform/reports/schedules/?tenant=${tenantId}`);
                setSchedules(r.results); setMsg("Publication scheduled. Run publish_due_reports from cron/celery beat.");
              } catch (ex: any) { setErr(ex.message); }
            }}>Schedule</button>
          </>
        )}
        {["HEC", "QEC", "PREE", "RIPE"].includes(reportType) && (
          <button className="um-btn um-btn-primary" disabled={busy === reportType} onClick={async () => {
            setBusy(reportType); setErr("");
            const report = reportType.toLowerCase();
            try { await downloadApi(`/v1/platform/reports/tenant/${report}/?tenant_id=${tenantId}`, `${reportType}-report.xlsx`); }
            catch (ex: any) { setErr(ex.message); } finally { setBusy(""); }
          }}>
            {busy === reportType ? "Preparing…" : `Download ${reportType} workbook`}
          </button>
        )}
        {reportType === "TTS" && <span className="um-sub">TTS dossiers are individual PDFs — use the TTS button on each staff row.</span>}
      </div>

      {tplInfo && (
        <p className="um-sub" style={{ margin: "0 0 10px" }}>
          {reportType === "SAR" ? <>Active proforma: {tplInfo} · coverage: {covered}/{staff.length} staff have a SAR in this cycle</> : reportType === "HEC" ? "HEC HES Faculty Detail 2023-24/2024-25 — one row per active faculty member, exact HEC column order." : reportType === "QEC" ? "QEC self-assessment — verified course files, CLO/PLO attainment, student feedback and missing evidence." : reportType === "PREE" ? "PREE program review — PSG-2023 eight standards, enrollment, course-file evidence and corrective actions." : reportType === "RIPE" ? "RIPE/IPER institutional portfolio — department faculty distribution, qualifications and enrollment ratios." : "TTS dossiers — verified qualifications, experience, publications and supervision evidence."}
        </p>
      )}

      {schedules.length > 0 && reportType === "SAR" && (
        <div className="um-card" style={{ marginBottom: 10 }}>
          <strong>Scheduled publications</strong>{" "}
          <span className="um-sub">{schedules.slice(0, 4).map((x) => `${x.cycle}: ${new Date(x.run_at).toLocaleString()} (${x.status})`).join(" · ")}</span>
        </div>
      )}

      {/* step 3: staff rows */}
      <div className="um-card">
        <table className="um-table">
          <thead>
            <tr>
              <th>Staff member</th><th>Designation</th><th>Pool rows</th><th>Verified</th>
              <th>{reportType === "SAR" ? "SAR status" : "Outputs"}</th><th>Claimed</th><th>Verified marks</th><th></th>
            </tr>
          </thead>
          <tbody>
            {staff.map((s) => {
              const sar = sarByEmp[s.id];
              return (
                <tr key={s.id}>
                  <td><strong>{s.full_name}</strong><br /><small><code>{s.p_no}</code>{s.department ? ` · ${s.department}` : ""}</small></td>
                  <td>{s.designation}</td>
                  <td>{s.records}</td>
                  <td style={{ color: s.verified ? "var(--um-ok)" : "inherit" }}>{s.verified}</td>
                  <td>{reportType === "SAR" ? (sar ? sar.status : <span className="um-sub">not generated</span>) : reportType === "TTS" ? <span className="um-sub">dossier available</span> : <span className="um-sub">included in workbook</span>}</td>
                  <td>{reportType === "SAR" && sar?.total_claimed && sar.total_claimed !== "None" ? sar.total_claimed : "—"}</td>
                  <td style={{ color: "var(--um-ok)" }}>{reportType === "SAR" && sar?.total_verified && sar.total_verified !== "None" ? sar.total_verified : "—"}</td>
                  <td style={{ whiteSpace: "nowrap" }}>
                    {reportType === "SAR" && sar && <a className="um-btn" href={`/platform/reports/sar/${sar.id}`}>View</a>}{" "}
                    {reportType === "SAR" && (
                      <button className="um-btn" disabled={busy === s.id || !cycleId} onClick={() => generate(s.id)}>
                        {busy === s.id ? "…" : sar ? "Regenerate" : "Generate"}
                      </button>
                    )}{" "}
                    {(["academic", "compact", "dossier"] as const).map((fmt) => (
                      <button key={fmt} className="um-btn" title={`${fmt} CV`}
                        onClick={() => downloadApi(`/v1/platform/reports/cv/${s.id}/?cv_format=${fmt}`, `CV-${fmt}-${s.p_no}.pdf`).catch((ex) => setErr(ex.message))}>
                        {fmt === "academic" ? "CV" : fmt === "compact" ? "CV-C" : "CV-D"}
                      </button>
                    ))}{" "}
                    {reportType === "TTS" && (
                      <button className="um-btn" onClick={() => downloadApi(`/v1/platform/reports/tts/${s.id}/`, `TTS-${s.p_no}.pdf`).catch((ex) => setErr(ex.message))}>
                        TTS
                      </button>
                    )}
                  </td>
                </tr>
              );
            })}
            {!staff.length && <tr><td colSpan={8}>{tenant ? `${tenant.name} has no staff in the pool yet.` : "Select a university."}</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
