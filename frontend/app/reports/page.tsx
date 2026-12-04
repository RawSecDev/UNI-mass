"use client";

import { useEffect, useState } from "react";

import { Hero, Kpi, Panel } from "@/components/bits";
import { Topbar } from "@/components/topbar";
import { api } from "@/lib/api";

export default function ReportsPage() {
  const [d, setD] = useState<any>(null);
  const [err, setErr] = useState("");

  useEffect(() => {
    api<any>("/v1/workspace/efficiency/").then(setD).catch((e) => setErr(e.message));
  }, []);

  const t = d?.tasks ?? {};
  const o = d?.oric ?? {};
  const onTimePct = t.acted ? Math.round((t.on_time / t.acted) * 100) : null;

  return (
    <>
      <Topbar />
      <Hero compact eyebrow="Transparency" title="Efficiency Report"
        lede="Computed from real system data — presence, desk speed, SAR record, ORIC output. Nothing self-declared." />
      <section className="um-section">
        {err && <div className="um-alert">{err}</div>}
        {!d && !err && <span className="um-muted">Loading…</span>}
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
