"use client";

import { useEffect, useState } from "react";

import { Hero, Kpi, Panel } from "@/components/bits";
import { api, downloadApi, uploadApi } from "@/lib/api";

export default function ReportsPage() {
  const [d, setD] = useState<any>(null);
  const [err, setErr] = useState("");
  const [me, setMe] = useState<any>(null);
  const [downloading, setDownloading] = useState("");
  const [templates, setTemplates] = useState<any[]>([]);
  const [datasets, setDatasets] = useState<any[]>([]);
  const [importDataset, setImportDataset] = useState("");
  const [importFile, setImportFile] = useState<File | null>(null);
  const [importMsg, setImportMsg] = useState("");
  const [runs, setRuns] = useState<any[]>([]);
  const [quality, setQuality] = useState<any>(null);
  const [running, setRunning] = useState(false);

  useEffect(() => {
    api<any>("/v1/workspace/efficiency/").then(setD).catch((e) => setErr(e.message));
    api<any>("/v1/accounts/me").then(setMe).catch(() => {});
    api<any>("/v1/datapool/templates/").then((r) => setTemplates(r.results ?? [])).catch(() => {});
    api<any>("/v1/datapool/datasets/").then((r) => {
      const rows = r.results ?? []; setDatasets(rows);
      if (rows[0]) setImportDataset(rows[0].id);
    }).catch(() => {});
    api<any>("/v1/datapool/quality/").then(setQuality).catch(() => {});
    loadRuns();
  }, []);

  function loadRuns() {
    api<any>("/v1/datapool/runs/").then((r) => setRuns(r.results ?? [])).catch(() => {});
  }

  useEffect(() => {
    if (!runs.some((r) => ["QUEUED", "RUNNING"].includes(r.status))) return;
    const timer = setTimeout(loadRuns, 2000);
    return () => clearTimeout(timer);
  }, [runs]);

  const t = d?.tasks ?? {};
  const o = d?.oric ?? {};
  const onTimePct = t.acted ? Math.round((t.on_time / t.acted) * 100) : null;
  const roles = (me?.roles ?? []).map((r: any) => r.role ?? r);
  const canExport = roles.some((r: string) => ["ADMIN", "REGISTRAR", "ORIC", "VC", "DEAN"].includes(r)) || me?.is_staff;

  async function runTemplate(id: string) {
    setRunning(true); setErr("");
    try {
      await api("/v1/datapool/runs/", { method: "POST", body: JSON.stringify({ template: id }) });
      loadRuns();
    } catch (e: any) { setErr(e.message); } finally { setRunning(false); }
  }

  async function downloadRun(id: string, code: string) {
    try { await downloadApi(`/v1/datapool/runs/${id}/download/`, `${code}.xlsx`); }
    catch (e: any) { setErr(e.message); }
  }

  async function uploadImport() {
    if (!importDataset || !importFile) { setErr("Choose a dataset and CSV file first."); return; }
    setImportMsg(""); setErr("");
    try {
      const created = await uploadApi("/v1/datapool/imports/", importFile, { dataset: importDataset });
      const valid = await api<any>(`/v1/datapool/imports/${created.id}/validate/`, { method: "POST", body: "{}" });
      if (valid.status !== "VALIDATED") {
        setImportMsg(`Validation failed: ${(valid.errors ?? []).map((x: any) => x.error).join("; ") || "invalid CSV"}`);
        return;
      }
      const committed = await api<any>(`/v1/datapool/imports/${created.id}/commit/`, { method: "POST", body: "{}" });
      setImportMsg(`Imported ${committed.committed_count} rows as draft/source=IMPORT records.`);
    } catch (e: any) { setErr(e.message); }
  }

  async function downloadReport(report: string) {
    setDownloading(report); setErr("");
    try {
      await downloadApi(`/v1/reports/tenant/${report}/`, `${report.toUpperCase()}-workbook.xlsx`);
    } catch (e: any) { setErr(e.message); } finally { setDownloading(""); }
  }

  return (
    <>
      <Hero compact eyebrow="Transparency" title="Efficiency Report"
        lede="Computed from real system data — presence, desk speed, SAR record, ORIC output. Nothing self-declared." />
      <section className="um-section">
        {err && <div className="um-alert">{err}</div>}
        {!d && !err && <span className="um-muted">Loading…</span>}
        {canExport && (
          <Panel title="Institutional exports" badge={<span className="um-status">new</span>} padded>
            <p className="um-sub">Generated from the verified tenant datapool. HES includes a validation sheet; PREE follows the eight PSG-2023 standards.</p>
            <div className="um-actions">
              {["hes", "qec", "pree", "ripe"].map((r) => (
                <button key={r} className="um-button um-button-primary" disabled={downloading === r} onClick={() => downloadReport(r)}>
                  {downloading === r ? "Preparing…" : `${r === "hes" ? "HEC HES" : r === "qec" ? "QEC" : r === "pree" ? "PREE" : "RIPE/IPER"} workbook`}
                </button>
              ))}
            </div>
          </Panel>
        )}
        {canExport && quality && (
          <Panel title="Data quality readiness" badge={<span className="um-status">{quality.blockers ? "action needed" : "ready"}</span>} padded>
            <div className="um-grid um-grid-4" style={{ marginBottom: 10 }}>
              <Kpi label="Readiness" value={`${quality.readiness}%`} detail="computed from configured rules" />
              <Kpi label="Blockers" value={quality.blockers} detail="must be fixed" />
              <Kpi label="Warnings" value={quality.warnings} detail="review recommended" />
              <Kpi label="Findings" value={quality.issues} detail="active quality issues" />
            </div>
            <div className="um-table-wrap">
              <table className="um-table">
                <thead><tr><th>Rule</th><th>Severity</th><th>Record</th><th>Problem</th></tr></thead>
                <tbody>
                  {(quality.rows ?? []).slice(0, 8).map((q: any, i: number) => (
                    <tr key={i}><td>{q.message}</td><td>{q.severity}</td><td className="um-mono">{q.record_model}</td><td>{q.details?.problem ?? "—"}</td></tr>
                  ))}
                  {(quality.rows ?? []).length === 0 && <tr><td colSpan={4} className="um-muted">No open data-quality findings.</td></tr>}
                </tbody>
              </table>
            </div>
          </Panel>
        )}
        {canExport && datasets.length > 0 && (
          <Panel title="Bulk CSV capture" badge={<span className="um-status">validated</span>} padded>
            <p className="um-sub">Import publications, teaching assignments, or enrollment aggregates. Rows validate first and enter as reversible source=IMPORT drafts.</p>
            <div className="um-actions" style={{ alignItems: "center" }}>
              <select className="um-input" value={importDataset} onChange={(e) => setImportDataset(e.target.value)} style={{ maxWidth: 320 }}>
                {datasets.map((x) => <option key={x.id} value={x.id}>{x.label}</option>)}
              </select>
              <input className="um-input" type="file" accept=".csv" onChange={(e) => setImportFile(e.target.files?.[0] ?? null)} style={{ maxWidth: 320 }} />
              <button className="um-button um-button-primary" onClick={uploadImport}>Validate & import</button>
            </div>
            {importMsg && <p className="um-sub" style={{ marginTop: 8 }}>{importMsg}</p>}
          </Panel>
        )}
        {canExport && templates.length > 0 && (
          <Panel title="Configurable report runs" badge={<span className="um-status">datapool v2</span>} padded>
            <p className="um-sub">Template-driven reports run asynchronously, keep a hash-verified artifact, and remain downloadable here.</p>
            <div className="um-actions" style={{ marginBottom: 12 }}>
              {templates.map((t) => (
                <button key={t.id} className="um-button um-button-primary" disabled={running} onClick={() => runTemplate(t.id)}>
                  {running ? "Queuing…" : `Run ${t.label}`}
                </button>
              ))}
            </div>
            <div className="um-table-wrap">
              <table className="um-table">
                <thead><tr><th>Template</th><th>Status</th><th>SHA-256</th><th></th></tr></thead>
                <tbody>
                  {runs.map((r) => (
                    <tr key={r.id}>
                      <td>{r.template} v{r.version}</td><td>{r.status}</td>
                      <td className="um-mono">{r.artifact_sha256 ? r.artifact_sha256.slice(0, 12) + "…" : "—"}</td>
                      <td>{r.status === "DONE" && <button className="um-button um-button-secondary um-btn--compact" onClick={() => downloadRun(r.id, r.template)}>Download</button>}</td>
                    </tr>
                  ))}
                  {runs.length === 0 && <tr><td colSpan={4} className="um-muted">No report runs yet.</td></tr>}
                </tbody>
              </table>
            </div>
          </Panel>
        )}
        {d && (
          <>
            <div className="um-grid um-grid-4" style={{ marginBottom: 14 }}>
              <Kpi label="Days present" value={d.presence_days} detail={d.last_presence ? `last: ${d.last_presence}` : "no records yet"} />
              <Kpi label="Desk tasks" value={t.acted ?? 0} detail={`${t.pending ?? 0} pending · ${onTimePct != null ? onTimePct + "% on time" : "no SLA data"}`} />
              <Kpi label="SAR record" value={d.sars.length} detail={d.sars[0]?.grade ? `latest: ${d.sars[0].grade}` : "no submissions"} />
              <Kpi label="ORIC verified" value={(o.publications ?? 0) + (o.grants ?? 0) + (o.projects ?? 0)} detail={`${o.publications} pubs · ${o.grants} grants · ${o.projects} projects`} />
            </div>

            <div className="um-grid um-grid-2">
              <Panel title="SAR history" badge={<span className="um-status">per cycle</span>}>
                <div className="um-table-wrap">
                  <table className="um-table">
                    <thead><tr><th>Cycle</th><th>Status</th><th>Claimed</th><th>Verified</th><th>Grade</th></tr></thead>
                    <tbody>
                      {d.sars.map((s: any, i: number) => (
                        <tr key={i}>
                          <td>{s.cycle}</td><td>{s.status}</td>
                          <td className="um-mono">{s.claimed || "—"}</td>
                          <td className="um-mono">{s.verified || "—"}</td>
                          <td><strong>{s.grade || "—"}</strong></td>
                        </tr>
                      ))}
                      {d.sars.length === 0 && <tr><td colSpan={5} className="um-muted">No SARs yet.</td></tr>}
                    </tbody>
                  </table>
                </div>
              </Panel>

              <Panel title="Duty & desk" badge={<span className="um-status">system-verified</span>}>
                <div className="um-table-wrap">
                  <table className="um-table">
                    <tbody>
                      <tr><td className="um-muted">Presence days</td><td className="um-mono"><strong>{d.presence_days}</strong></td></tr>
                      <tr><td className="um-muted">Tasks acted</td><td className="um-mono"><strong>{t.acted ?? 0}</strong></td></tr>
                      <tr><td className="um-muted">Acted on time</td><td className="um-mono"><strong>{t.on_time ?? 0}</strong> {onTimePct != null && `(${onTimePct}%)`}</td></tr>
                      <tr><td className="um-muted">Pending now</td><td className="um-mono"><strong>{t.pending ?? 0}</strong></td></tr>
                    </tbody>
                  </table>
                </div>
              </Panel>
            </div>
          </>
        )}
      </section>
    </>
  );
}
