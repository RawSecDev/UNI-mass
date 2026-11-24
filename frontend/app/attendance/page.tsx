"use client";

import { useEffect, useRef, useState } from "react";

import { Hero, Panel } from "@/components/bits";
import { fmtHMS, useDutyToday } from "@/components/dutyclock";
import { Topbar } from "@/components/topbar";
import { api } from "@/lib/api";

const DUTY_SECONDS = 8 * 3600;

export default function AttendancePage() {
  const { record, loaded, refresh } = useDutyToday();
  const [history, setHistory] = useState<any[]>([]);
  const [marking, setMarking] = useState(false);
  const [msg, setMsg] = useState("");
  const [left, setLeft] = useState<number | null>(null);
  const timer = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    api<any[]>("/v1/accounts/attendance/").then(setHistory).catch(() => {});
  }, [record]);

  useEffect(() => {
    if (!record) { setLeft(null); return; }
    const end = new Date(record.check_in).getTime() + DUTY_SECONDS * 1000;
    const tick = () => setLeft(Math.round((end - Date.now()) / 1000));
    tick();
    timer.current = setInterval(tick, 1000);
    return () => { if (timer.current) clearInterval(timer.current); };
  }, [record]);

  async function markPresent() {
    setMarking(true); setMsg("");
    try {
      await api("/v1/accounts/attendance/present/", { method: "POST" });
      setMsg("Presence marked — duty clock started.");
      await refresh();
    } catch (e: any) { setMsg(e.message); }
    setMarking(false);
  }

  const progress = record && left != null
    ? Math.min(100, Math.max(0, ((DUTY_SECONDS - left) / DUTY_SECONDS) * 100))
    : 0;

  return (
    <>
      <Topbar />
      <Hero
        compact
        eyebrow="Daily presence"
        title="Duty Clock"
        lede="Mark present once when you arrive — your 8-hour duty counts down in the top bar all day."
      />
      <section className="uaf-section">
        <div className="uaf-grid uaf-grid-2">
          <Panel title="Today" badge={<span className="uaf-status">{new Date().toLocaleDateString()}</span>}>
            <div style={{ padding: 18 }}>
              {!loaded ? (
                <span className="uaf-muted">Loading…</span>
              ) : !record ? (
                <div style={{ textAlign: "center", padding: "18px 0" }}>
                  <div className="uaf-muted" style={{ marginBottom: 14, fontSize: 13 }}>
                    You have not marked present today.
                  </div>
                  <button className="uaf-button" onClick={markPresent} disabled={marking}
                    style={{
                      padding: "13px 34px", fontSize: 15, fontWeight: 700, borderRadius: 10,
                      background: "#ffae00", border: "1px solid #d98e00", color: "#2a1a00",
                      boxShadow: "0 2px 10px rgba(255,174,0,.35)", cursor: "pointer",
                    }}>
                    {marking ? "Marking…" : "◷ Mark Present"}
                  </button>
                </div>
              ) : (
                <>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: 13 }}>
                    <span className="uaf-muted">Checked in</span>
                    <strong>{new Date(record.check_in).toLocaleTimeString()}</strong>
                  </div>
                  <div style={{ display: "flex", justifyContent: "space-between", fontSize: 13, marginTop: 6 }}>
                    <span className="uaf-muted">Duty ends</span>
                    <strong>{new Date(record.duty_end).toLocaleTimeString()}</strong>
                  </div>
                  <div style={{
                    margin: "16px 0 8px", textAlign: "center",
                    fontFamily: "Geist Mono, monospace", fontSize: 44, fontWeight: 800,
                    letterSpacing: 2, color: left != null && left <= 0 ? "var(--uaf-gray-900)" : "inherit",
                    textShadow: left != null && left > 0 ? "0 0 18px rgba(255,190,60,.35)" : "none",
                  }}>
                    {left == null ? "—" : left <= 0 ? "DUTY OVER" : fmtHMS(left)}
                  </div>
                  <div className="uaf-progress" style={{ height: 8 }}>
                    <span style={{ width: `${progress}%`, background: "#ffae00" }} />
                  </div>
                  <div className="uaf-muted" style={{ fontSize: 11, marginTop: 6, textAlign: "center" }}>
                    {progress.toFixed(0)}% of 8-hour duty completed
                  </div>
                </>
              )}
              {msg && <div className="uaf-muted" style={{ marginTop: 12, fontSize: 12 }}>{msg}</div>}
            </div>
          </Panel>

          <Panel title={`Recent (${history.length})`} badge={<span className="uaf-status">last 30 days</span>}>
            <div className="uaf-table-wrap">
              <table className="uaf-table">
                <thead>
                  <tr><th>Date</th><th>Check-in</th><th>Duty end</th><th>Status</th></tr>
                </thead>
                <tbody>
                  {history.map((r) => {
                    const done = new Date(r.duty_end).getTime() < Date.now();
                    return (
                      <tr key={r.id}>
                        <td className="uaf-mono">{r.date}</td>
                        <td className="uaf-mono">{new Date(r.check_in).toLocaleTimeString()}</td>
                        <td className="uaf-mono">{new Date(r.duty_end).toLocaleTimeString()}</td>
                        <td>{done
                          ? <span className="uaf-status">completed</span>
                          : <span className="uaf-status uaf-status-pending">on duty</span>}</td>
                      </tr>
                    );
                  })}
                  {history.length === 0 && (
                    <tr><td colSpan={4} className="uaf-muted">No presence records yet.</td></tr>
                  )}
                </tbody>
              </table>
            </div>
          </Panel>
        </div>
      </section>
    </>
  );
}
