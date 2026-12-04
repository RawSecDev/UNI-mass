"use client";

import { useEffect, useState } from "react";

import { api } from "@/lib/api";

export default function ReportsPage() {
  const [blocks, setBlocks] = useState<any[]>([]);
  const [sars, setSars] = useState<any[]>([]);
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState("");
  const [cycleSel, setCycleSel] = useState<Record<string, string>>({});

  const load = () => {
    api<any>("/v1/platform/reports/templates/").then((r) => {
      setBlocks(r.results);
      const sel: Record<string, string> = {};
      for (const b of r.results) if (b.cycles.length) sel[b.tenant_id] = b.cycles[0].id;
      setCycleSel(sel);
    }).catch((e) => setErr(e.message));
    api<any>("/v1/platform/reports/sars/").then((r) => setSars(r.results)).catch(() => {});
  };
  useEffect(() => { load(); }, []);

  const generate = async (tenantId: string) => {
    const cycle = cycleSel[tenantId];
    if (!cycle) { setErr("Pick a cycle first."); return; }
    setBusy(tenantId); setErr(""); setMsg("");
    try {
      const r = await api<any>("/v1/platform/reports/generate/", {
        method: "POST", body: JSON.stringify({ tenant_id: tenantId, cycle_id: cycle }),
      });
      setMsg(`${r.tenant} · ${r.cycle}: ${r.created} SARs created, ${r.rescored} rescored${r.errors ? `, ${r.errors} errors` : ""}.`);
      await load();
    } catch (ex: any) { setErr(ex.message); } finally { setBusy(""); }
  };

  return (
    <div className="um-page">
      <div className="um-pagehead">
        <div>
          <h1 className="um-h1">Reports</h1>
          <p className="um-sub">Proforma-driven report generation from the datapool — the template's parameters are scored against verified pool records, per staff member, in bulk.</p>
        </div>
      </div>

      {err && <div className="um-card" style={{ borderColor: "var(--um-danger)", color: "var(--um-danger)" }}>{err}</div>}
      {msg && <div className="um-card" style={{ borderColor: "var(--um-ok)", color: "var(--um-ok)" }}>{msg}</div>}

      {blocks.map((b) => (
        <div className="um-card" key={b.tenant_id}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
            <div>
              <h3 className="um-h3" style={{ margin: 0 }}>{b.tenant}</h3>
              <p className="um-sub" style={{ margin: "4px 0 0" }}>
                {b.templates.length
                  ? b.templates.map((t: any) => `${t.name} v${t.version} — ${t.sections} sections · ${t.parameters} parameters`).join("  |  ")
                  : "No active proforma template — seed one for this tenant first."}
              </p>
            </div>
            <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
              <select className="um-input" value={cycleSel[b.tenant_id] ?? ""}
                onChange={(e) => setCycleSel({ ...cycleSel, [b.tenant_id]: e.target.value })}>
                {!b.cycles.length && <option value="">No cycles</option>}
                {b.cycles.map((c: any) => <option key={c.id} value={c.id}>{c.name} ({c.status})</option>)}
              </select>
              <button className="um-btn um-btn-primary" disabled={busy === b.tenant_id || !b.cycles.length || !b.templates.length}
                onClick={() => generate(b.tenant_id)}>
                {busy === b.tenant_id ? "Generating…" : "Generate SARs from pool"}
              </button>
            </div>
          </div>
        </div>
      ))}

      <div className="um-card">
        <h3 className="um-h3">Generated reports — all universities</h3>
        <table className="um-table">
          <thead><tr><th>Staff</th><th>P.No</th><th>University</th><th>Cycle</th><th>Status</th><th>Claimed</th><th>Verified</th><th>Updated</th></tr></thead>
          <tbody>
            {sars.map((s) => (
              <tr key={s.id}>
                <td><strong>{s.employee}</strong></td>
                <td><code>{s.p_no}</code></td>
                <td>{s.tenant}</td>
                <td>{s.cycle}</td>
                <td>{s.status}</td>
                <td>{s.total_claimed ?? "—"}</td>
                <td style={{ color: "var(--um-ok)" }}>{s.total_verified ?? "—"}</td>
                <td><small>{new Date(s.updated_at).toLocaleDateString()}</small></td>
              </tr>
            ))}
            {!sars.length && <tr><td colSpan={8}>No reports generated yet — use the generation console above.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
