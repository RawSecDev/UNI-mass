"use client";

import { useEffect, useMemo, useState } from "react";

import { Hero, Panel } from "@/components/bits";
import { fmtHMS, useDutyToday } from "@/components/dutyclock";
import { Topbar } from "@/components/topbar";
import { api } from "@/lib/api";

const KIND_STYLE: Record<string, { dot: string; label: string }> = {
  MEETING: { dot: "#ffae00", label: "Meeting" },
  CLASS: { dot: "#52aeff", label: "Class" },
  DEADLINE: { dot: "#ff5c5c", label: "Deadline" },
  EVENT: { dot: "#7dd87d", label: "Event" },
  LEAVE: { dot: "#b48aff", label: "Leave" },
  TASK: { dot: "#ff8c42", label: "Desk task" },
  SAR_DEADLINE: { dot: "#ff5c8a", label: "SAR deadline" },
  PRESENCE: { dot: "#34d399", label: "Present" },
  OTHER: { dot: "#9aa", label: "Other" },
};

function monthKey(d: Date) { return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`; }
function iso(d: Date) { return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; }

export default function WorkspacePage() {
  const today = new Date();
  const [cursor, setCursor] = useState(new Date(today.getFullYear(), today.getMonth(), 1));
  const [sel, setSel] = useState(iso(today));
  const [items, setItems] = useState<any[]>([]);
  const [form, setForm] = useState({ title: "", kind: "MEETING", date: iso(today), time: "10:00", location: "", description: "", scope: "PERSONAL" });
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");
  const { record } = useDutyToday();
  const [left, setLeft] = useState<number | null>(null);
  const [wtab, setWtab] = useState("calendar");
  const [meetings, setMeetings] = useState<any[]>([]);

  useEffect(() => {
    const from = iso(today), to = iso(new Date(today.getTime() + 90 * 864e5));
    api<any>(`/v1/workspace/events/?from=${from}&to=${to}`)
      .then((d) => setMeetings((d.results ?? d).filter((e: any) => e.kind === "MEETING")))
      .catch(() => {});
  }, []);

  const first = new Date(cursor.getFullYear(), cursor.getMonth(), 1);
  const last = new Date(cursor.getFullYear(), cursor.getMonth() + 1, 0);

  useEffect(() => {
    api<any>(`/v1/workspace/agenda/?from=${iso(first)}&to=${iso(last)}`)
      .then((d) => setItems(d.items ?? [])).catch(() => setItems([]));
  }, [monthKey(cursor)]);

  useEffect(() => {
    if (!record) { setLeft(null); return; }
    const end = new Date(record.check_in).getTime() + 8 * 3600e3;
    const t = setInterval(() => setLeft(Math.round((end - Date.now()) / 1000)), 1000);
    return () => clearInterval(t);
  }, [record]);

  const byDay = useMemo(() => {
    const m: Record<string, any[]> = {};
    for (const it of items) (m[it.date] ??= []).push(it);
    return m;
  }, [items]);

  const cells: (Date | null)[] = [];
  for (let i = 0; i < (first.getDay() + 6) % 7; i++) cells.push(null); // Mon-first
  for (let d = 1; d <= last.getDate(); d++) cells.push(new Date(cursor.getFullYear(), cursor.getMonth(), d));

  async function createEvent() {
    if (!form.title.trim()) { setMsg("Title required."); return; }
    setSaving(true); setMsg("");
    try {
      await api("/v1/workspace/events/", {
        method: "POST",
        body: JSON.stringify({
          title: form.title, kind: form.kind, scope: form.scope,
          location: form.location, description: form.description,
          start: `${form.date}T${form.time}:00`,
        }),
      });
      setMsg("Event added.");
      setForm((f) => ({ ...f, title: "", location: "", description: "" }));
      const d = await api<any>(`/v1/workspace/agenda/?from=${iso(first)}&to=${iso(last)}`);
      setItems(d.items ?? []);
    } catch (e: any) { setMsg(e.message); }
    setSaving(false);
  }

  return (
    <>
      <Topbar />
      <Hero compact eyebrow="Office workspace" title="My Workspace"
        lede="One calendar for meetings, classes, deadlines and your daily presence." />
      <section className="uaf-section">
        {/* today strip */}
        <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginBottom: 14 }}>
          <span style={{ padding: "7px 14px", borderRadius: 999, fontSize: 12.5, fontWeight: 650, border: "1.5px solid var(--uaf-gray-400)", background: "var(--uaf-panel-alt, rgba(128,128,128,.07))" }}>
            {today.toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long" })}
          </span>
          {record && left != null && (
            <span style={{ padding: "7px 14px", borderRadius: 999, fontSize: 12.5, fontWeight: 700, fontFamily: "Geist Mono, monospace", border: "1.5px solid #e6a700", background: "linear-gradient(180deg, rgba(255,200,80,.3), rgba(255,174,0,.22))" }}>
              ◷ duty {left <= 0 ? "over" : fmtHMS(left)}
            </span>
          )}
          <span className="uaf-muted" style={{ fontSize: 12, alignSelf: "center" }}>
            {byDay[iso(today)]?.length ?? 0} items today
          </span>
        </div>

        {/* workspace tabs */}
        <div style={{ display: "flex", gap: 6, marginBottom: 14 }}>
          {[["calendar", "▦ Calendar"], ["day", "◷ My Day"], ["meetings", "◉ Meetings"]].map(([k, l]) => {
            const active = wtab === k;
            return (
              <button key={k} className="sar-tab" onClick={() => setWtab(k)} style={{
                padding: "9px 20px", borderRadius: 9, cursor: "pointer", fontSize: 13,
                fontWeight: active ? 700 : 500, color: "inherit",
                background: active ? "linear-gradient(180deg, rgba(255,200,80,.35), rgba(255,174,0,.28))" : "var(--uaf-panel-alt, rgba(128,128,128,.07))",
                border: active ? "1.5px solid #e6a700" : "1.5px solid var(--uaf-gray-400, rgba(128,128,128,.35))",
                boxShadow: active ? "0 0 12px rgba(255,190,60,.4)" : "none",
              }}>{l}</button>
            );
          })}
        </div>

        {wtab === "day" && (
          <Panel title={`My Day — ${new Date(sel + "T00:00").toLocaleDateString(undefined, { weekday: "long", day: "numeric", month: "long" })}`}
            badge={<span className="uaf-status">{(byDay[sel] ?? []).length} items</span>}>
            <div style={{ padding: 12 }}>
              <input className="uaf-input" type="date" value={sel} onChange={(e) => setSel(e.target.value)} style={{ marginBottom: 10, maxWidth: 200 }} />
              {(byDay[sel] ?? []).length === 0 && <div className="uaf-muted">Free day — nothing scheduled.</div>}
              <div style={{ borderLeft: "2px solid #e6a700", marginLeft: 8, paddingLeft: 18, display: "grid", gap: 12 }}>
                {(byDay[sel] ?? []).slice().sort((a, b) => (a.time ?? "99").localeCompare(b.time ?? "99")).map((it, i) => (
                  <div key={i} style={{ position: "relative" }}>
                    <span style={{ position: "absolute", left: -23.5, top: 4, width: 9, height: 9, borderRadius: "50%", background: (KIND_STYLE[it.kind] ?? KIND_STYLE.OTHER).dot, boxShadow: `0 0 8px ${(KIND_STYLE[it.kind] ?? KIND_STYLE.OTHER).dot}` }} />
                    <div className="uaf-mono" style={{ fontSize: 11, opacity: .7 }}>{it.time ?? "all day"}</div>
                    <div style={{ fontWeight: 650, fontSize: 14 }}>{it.title}</div>
                    <div className="uaf-muted" style={{ fontSize: 12 }}>{(KIND_STYLE[it.kind] ?? KIND_STYLE.OTHER).label}{it.sub ? ` · ${it.sub}` : ""}</div>
                  </div>
                ))}
              </div>
            </div>
          </Panel>
        )}

        {wtab === "meetings" && (
          <Panel title={`Meetings (${meetings.length})`} badge={<span className="uaf-status">next 90 days</span>}>
            <div className="uaf-table-wrap">
              <table className="uaf-table">
                <thead><tr><th>When</th><th>Meeting</th><th>Location</th><th>Scope</th><th>Organizer</th></tr></thead>
                <tbody>
                  {meetings.map((m: any) => (
                    <tr key={m.id}>
                      <td className="uaf-mono">{new Date(m.start).toLocaleString(undefined, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })}</td>
                      <td><strong>{m.title}</strong>{m.description && <div className="uaf-muted" style={{ fontSize: 11 }}>{m.description}</div>}</td>
                      <td>{m.location || "—"}</td>
                      <td><span className="uaf-status">{m.scope.toLowerCase()}</span></td>
                      <td className="uaf-muted">{m.owner_name || "—"}</td>
                    </tr>
                  ))}
                  {meetings.length === 0 && <tr><td colSpan={5} className="uaf-muted">No meetings scheduled.</td></tr>}
                </tbody>
              </table>
            </div>
          </Panel>
        )}

        {wtab === "calendar" && (
        <div className="uaf-grid" style={{ gridTemplateColumns: "2.1fr 1fr", alignItems: "start" }}>
          {/* month grid */}
          <Panel title={cursor.toLocaleDateString(undefined, { month: "long", year: "numeric" })}
            badge={
              <span style={{ display: "flex", gap: 6 }}>
                <button className="uaf-button uaf-button-secondary uaf-btn--compact" onClick={() => setCursor(new Date(cursor.getFullYear(), cursor.getMonth() - 1, 1))}>‹</button>
                <button className="uaf-button uaf-button-secondary uaf-btn--compact" onClick={() => { setCursor(new Date(today.getFullYear(), today.getMonth(), 1)); setSel(iso(today)); }}>Today</button>
                <button className="uaf-button uaf-button-secondary uaf-btn--compact" onClick={() => setCursor(new Date(cursor.getFullYear(), cursor.getMonth() + 1, 1))}>›</button>
              </span>}>
            <div style={{ padding: 12 }}>
              <div style={{ display: "grid", gridTemplateColumns: "repeat(7,1fr)", gap: 4, fontSize: 11, fontWeight: 700, opacity: .6, padding: "0 2px 6px" }}>
                {["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"].map((d) => <div key={d} style={{ textAlign: "center" }}>{d}</div>)}
              </div>
              <div style={{ display: "grid", gridTemplateColumns: "repeat(7,1fr)", gap: 4 }}>
                {cells.map((d, i) => {
                  if (!d) return <div key={`x${i}`} />;
                  const key = iso(d);
                  const dayItems = byDay[key] ?? [];
                  const isSel = key === sel;
                  const isToday = key === iso(today);
                  return (
                    <button key={key} onClick={() => setSel(key)}
                      style={{
                        minHeight: 64, padding: "5px 6px", borderRadius: 8, cursor: "pointer",
                        textAlign: "left", fontSize: 12, display: "flex", flexDirection: "column", gap: 3,
                        background: isSel ? "linear-gradient(180deg, rgba(255,200,80,.28), rgba(255,174,0,.18))" : "var(--uaf-panel-alt, rgba(128,128,128,.05))",
                        border: isSel ? "1.5px solid #e6a700" : isToday ? "1.5px dashed #e6a700" : "1px solid var(--uaf-gray-400, rgba(128,128,128,.25))",
                        color: "inherit",
                      }}>
                      <span style={{ fontWeight: isToday ? 800 : 600, fontSize: 12 }}>{d.getDate()}</span>
                      <span style={{ display: "flex", gap: 3, flexWrap: "wrap" }}>
                        {dayItems.slice(0, 4).map((it, j) => (
                          <span key={j} title={it.title} style={{ width: 7, height: 7, borderRadius: "50%", background: (KIND_STYLE[it.kind] ?? KIND_STYLE.OTHER).dot }} />
                        ))}
                        {dayItems.length > 4 && <span style={{ fontSize: 9, opacity: .7 }}>+{dayItems.length - 4}</span>}
                      </span>
                    </button>
                  );
                })}
              </div>
              <div style={{ display: "flex", gap: 12, flexWrap: "wrap", marginTop: 10, fontSize: 11 }} className="uaf-muted">
                {Object.entries(KIND_STYLE).filter(([k]) => k !== "OTHER").map(([k, v]) => (
                  <span key={k} style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
                    <span style={{ width: 7, height: 7, borderRadius: "50%", background: v.dot, display: "inline-block" }} />{v.label}
                  </span>
                ))}
              </div>
            </div>
          </Panel>

          {/* day agenda + add event */}
          <div style={{ display: "flex", flexDirection: "column", gap: 14 }}>
            <Panel title={`Agenda — ${new Date(sel + "T00:00").toLocaleDateString(undefined, { day: "numeric", month: "short" })}`}
              badge={<span className="uaf-status">{(byDay[sel] ?? []).length} items</span>}>
              <div style={{ padding: "6px 0" }}>
                {(byDay[sel] ?? []).length === 0 && <div className="uaf-muted" style={{ padding: "10px 16px" }}>Nothing scheduled.</div>}
                {(byDay[sel] ?? []).map((it, i) => (
                  <div key={i} style={{ display: "flex", gap: 10, padding: "9px 16px", borderBottom: "1px solid var(--uaf-gray-200, rgba(128,128,128,.15))", alignItems: "flex-start" }}>
                    <span style={{ width: 9, height: 9, borderRadius: "50%", marginTop: 5, flexShrink: 0, background: (KIND_STYLE[it.kind] ?? KIND_STYLE.OTHER).dot, boxShadow: `0 0 6px ${(KIND_STYLE[it.kind] ?? KIND_STYLE.OTHER).dot}` }} />
                    <div style={{ flex: 1 }}>
                      <div style={{ fontSize: 13, fontWeight: 600 }}>{it.title}</div>
                      <div className="uaf-muted" style={{ fontSize: 11.5 }}>
                        {(KIND_STYLE[it.kind] ?? KIND_STYLE.OTHER).label}{it.time ? ` · ${it.time}` : ""}{it.sub ? ` · ${it.sub}` : ""}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </Panel>

            <Panel title="Add event" badge={<span className="uaf-status">workspace</span>}>
              <div style={{ padding: 14, display: "grid", gap: 9 }}>
                <input className="uaf-input" placeholder="Title" value={form.title}
                  onChange={(e) => setForm({ ...form, title: e.target.value })} />
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
                  <select className="uaf-input" value={form.kind} onChange={(e) => setForm({ ...form, kind: e.target.value })}>
                    <option value="MEETING">Meeting</option><option value="CLASS">Class</option>
                    <option value="DEADLINE">Deadline</option><option value="EVENT">Event</option>
                    <option value="LEAVE">Leave</option><option value="OTHER">Other</option>
                  </select>
                  <select className="uaf-input" value={form.scope} onChange={(e) => setForm({ ...form, scope: e.target.value })}>
                    <option value="PERSONAL">Personal</option><option value="DEPARTMENT">Department</option>
                    <option value="FACULTY">Faculty</option><option value="UNIVERSITY">University</option>
                  </select>
                  <input className="uaf-input" type="date" value={form.date} onChange={(e) => setForm({ ...form, date: e.target.value })} />
                  <input className="uaf-input" type="time" value={form.time} onChange={(e) => setForm({ ...form, time: e.target.value })} />
                </div>
                <input className="uaf-input" placeholder="Location (optional)" value={form.location}
                  onChange={(e) => setForm({ ...form, location: e.target.value })} />
                <textarea className="uaf-input" placeholder="Agenda / notes (optional)" rows={2} value={form.description}
                  onChange={(e) => setForm({ ...form, description: e.target.value })} />
                <button className="uaf-button" onClick={createEvent} disabled={saving}
                  style={{ padding: "11px", fontWeight: 700, borderRadius: 8, background: "#ffae00", border: "1px solid #d98e00", color: "#2a1a00", cursor: "pointer" }}>
                  {saving ? "Adding…" : "+ Add to calendar"}
                </button>
                {msg && <span className="uaf-muted" style={{ fontSize: 12 }}>{msg}</span>}
              </div>
            </Panel>
          </div>
        </div>
        )}
      </section>
    </>
  );
}
