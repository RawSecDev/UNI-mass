"use client";

import { Suspense, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";

import { Hero, Panel, StatusPill } from "@/components/bits";
import { Topbar } from "@/components/topbar";
import { api } from "@/lib/api";

type Param = {
  id: string;
  key: string;
  label: string;
  field_type: string;
  order: number;
  data_source: string;
  weight?: string | null;
  cap?: string | null;
  rule?: any;
  requires_evidence?: boolean;
  verifier_role?: string;
};

type Section = {
  id: string;
  key: string;
  title: string;
  max_marks?: string | null;
  parameters: Param[];
};

type Value = {
  parameter: string; number?: string | null; amount_million?: string | null;
  rows?: any[]; verified_score?: string | null; verifier_comment?: string;
  evidence?: { file_id: string; name: string; sha256?: string }[];
};

const PEN_STAGE: Record<string, string> = {
  hod_review: "G1", dean_review: "G2", vc_review: "G3",
};

function SARPage() {
  const params = useSearchParams();
  const reviewId = params.get("id");

  const [sars, setSars] = useState<any[]>([]);
  const [sar, setSar] = useState<any>(null);
  const [cat, setCat] = useState("A");
  const [draft, setDraft] = useState<Record<string, Value>>({});
  const [task, setTask] = useState<any>(null);   // my pending task for this SAR
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState("");
  const [pen, setPen] = useState({ marks: "", comments: "" });
  const [acting, setActing] = useState(false);

  useEffect(() => {
    api<any>("/v1/sar/sars").then((d) => {
      const list = d.results ?? [];
      setSars(list);
      const target = reviewId ?? list[0]?.id;
      if (target) loadSar(target);
    }).catch(() => {});
    api<any>("/v1/workflow/inbox?page_size=100").then((d) => {
      const t = (d.results ?? []).find((x: any) => x.subject_id === reviewId);
      setTask(t ?? null);
    }).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [reviewId]);

  async function loadSar(id: string) {
    const s = await api<any>(`/v1/sar/sars/${id}`);
    setSar(s);
    const map: Record<string, Value> = {};
    (s.values ?? []).forEach((v: any) => {
      map[v.parameter] = {
        parameter: v.parameter, number: v.number, amount_million: v.amount_million,
        rows: v.rows, verified_score: v.verified_score, verifier_comment: v.verifier_comment,
        evidence: v.evidence ?? [],
      };
    });
    setDraft(map);
  }

  const sections: Section[] = useMemo(() => sar?.template?.sections ?? [], [sar]);
  const active = sections.find((s) => s.key === cat);
  const breakdown = sar?.breakdown;
  const reviewer = !!task;                    // I hold a pending task on this SAR
  const editable = sar && !reviewer && ["DRAFT", "RETURNED", "REOPENED"].includes(sar.status);
  const penKey = PEN_STAGE[task?.stage_key ?? ""] ?? "G";

  function setVal(paramId: string, patch: Partial<Value>) {
    setDraft((d) => ({ ...d, [paramId]: { ...d[paramId], parameter: paramId, ...patch } }));
  }

  async function save() {
    if (!sar) return;
    setSaving(true); setMsg("");
    try {
      const res = await api<any>(`/v1/sar/sars/${sar.id}/save_values`, {
        method: "POST", body: JSON.stringify({ values: Object.values(draft) }),
      });
      setSar(res); setMsg("Draft saved.");
    } catch (e: any) { setMsg(e.message); }
    setSaving(false);
  }

  async function saveVerified() {
    if (!sar) return;
    setSaving(true); setMsg("");
    try {
      const res = await api<any>(`/v1/sar/sars/${sar.id}/save_verified`, {
        method: "POST",
        body: JSON.stringify({
          values: Object.values(draft)
            .filter((v) => v.verified_score !== undefined && v.verified_score !== null && v.verified_score !== "")
            .map((v) => ({
              parameter: v.parameter,
              verified_score: v.verified_score,
              verifier_comment: v.verifier_comment ?? "",
            })),
        }),
      });
      setSar(res); setMsg("Verified scores saved.");
    } catch (e: any) { setMsg(e.message); }
    setSaving(false);
  }

  async function savePen() {
    if (!sar) return;
    try {
      await api(`/v1/sar/sars/${sar.id}/pen_picture`, {
        method: "POST",
        body: JSON.stringify({ stage_key: penKey, marks: Number(pen.marks), comments: pen.comments }),
      });
      setMsg(`Pen picture ${penKey} saved.`);
      await loadSar(sar.id);
    } catch (e: any) { setMsg(e.message); }
  }

  async function actOnTask(action: string) {
    if (!task) return;
    setActing(true);
    try {
      await api(`/v1/workflow/inbox/${task.id}/act`, {
        method: "POST", body: JSON.stringify({ action }),
      });
      setTask(null);
      setMsg(`${action} — moved to next stage.`);
      await loadSar(sar.id);
    } catch (e: any) { setMsg(e.message); }
    setActing(false);
  }

  async function prefill() {
    if (!sar) return;
    setSaving(true); setMsg("");
    try {
      const r = await api<any>(`/v1/sar/sars/${sar.id}/prefill`, { method: "POST" });
      setMsg(`Prefilled ${r.created + r.updated} parameters from verified records.`);
      await loadSar(sar.id);
    } catch (e: any) { setMsg(e.message); }
    setSaving(false);
  }

  async function submit() {
    if (!sar) return;
    try {
      await api(`/v1/sar/sars/${sar.id}/submit`, { method: "POST" });
      await loadSar(sar.id);
    } catch (e: any) { alert(e.message); }
  }

  async function requestReopen() {
    const reason = prompt("Reason for reopening this SAR:");
    if (!reason) return;
    try {
      const r = await api<any>(`/v1/sar/sars/${sar.id}/request_reopen`, {
        method: "POST", body: JSON.stringify({ reason }),
      });
      setMsg(r.detail);
    } catch (e: any) { setMsg(e.message); }
  }

  async function fileGrievance() {
    const complaint = prompt("Describe your grievance:");
    if (!complaint) return;
    try {
      const r = await api<any>(`/v1/sar/sars/${sar.id}/grieve`, {
        method: "POST", body: JSON.stringify({ complaint }),
      });
      setMsg(r.detail);
    } catch (e: any) { setMsg(e.message); }
  }

  const pscore = (k: string) => breakdown?.params?.[k];
  const secScore = (k: string) => breakdown?.sections?.[k];

  async function uploadEvidence(paramId: string, file: File) {
    if (!sar || !file) return;
    const fd = new FormData();
    fd.append("file", file);
    fd.append("parameter", paramId);
    try {
      const res = await fetch(`/api/v1/sar/sars/${sar.id}/evidence`, {
        method: "POST",
        headers: { Authorization: `Bearer ${(await import("@/lib/api")).getToken() ?? ""}` },
        credentials: "same-origin",
        body: fd,
      });
      if (!res.ok) throw new Error(await res.text());
      setMsg(`Evidence uploaded: ${file.name}`);
      await loadSar(sar.id);
    } catch (e: any) {
      setMsg(`Upload failed: ${e.message}`);
    }
  }

  return (
    <>
      <Topbar />
      <Hero
        compact
        eyebrow="SAR 2026 · Faculty ≤10 Jan · HoD ≤20 Jan · Dean ≤31 Jan"
        title={reviewer ? "SAR review — authority desk" : "Self-Assessment Report"}
        lede={
          sar ? (
            <>
              {sar.employee_name} · {sar.cycle_name} — <StatusPill status={sar.status} />
              <br />
              Claimed {sar.total_claimed ?? "—"} · Verified {sar.total_verified ?? "—"} of 100
              {reviewer && <><br /><span className="uaf-status uaf-status-pending">{task.stage_label}</span></>}
            </>
          ) : "Loading…"
        }
      />
      <section className="uaf-section">
        <div className="uaf-stepper" style={{ marginBottom: 8 }}>
          {sections.map((s) => (
            <button key={s.key} className="uaf-step" data-state={cat === s.key ? "active" : "idle"} onClick={() => setCat(s.key)}>
              <span className="uaf-step-dot" />
              {s.key}
              <span className="uaf-muted uaf-mono">
                {secScore(s.key)?.claimed?.toFixed(1) ?? "0"} / {secScore(s.key)?.max ?? s.max_marks}
              </span>
            </button>
          ))}
          <span style={{ marginLeft: "auto", alignSelf: "center" }} className="uaf-mono">
            Grand: <strong>{breakdown?.grand?.toFixed(1) ?? "0"}</strong> / 100
          </span>
        </div>

        {active && (
          <Panel
            title={`Category ${active.key} — ${active.title}`}
            badge={<span className="uaf-badge">max {secScore(active.key)?.max ?? active.max_marks}</span>}
          >
            <div className="uaf-table-wrap">
              <table className="uaf-table">
                <thead>
                  <tr>
                    <th>Parameter</th><th>Wt.</th>
                    <th>{active.parameters.some((p) => p.field_type === "MONEY_MILLION") ? "Count / M Rs" : "Count"}</th>
                    <th>Score</th><th>Verified</th><th>Source</th><th>Evidence</th>
                  </tr>
                </thead>
                <tbody>
                  {active.parameters.map((p) => {
                    const v = draft[p.id] ?? {};
                    const isMoney = p.field_type === "MONEY_MILLION";
                    const prefilled = (v.rows?.length ?? 0) > 0;
                    return (
                      <tr key={p.id}>
                        <td style={{ maxWidth: 420 }}>
                          {p.label}
                          {p.requires_evidence && <span className="uaf-status" style={{ marginLeft: 8 }}>evidence</span>}
                          {prefilled && (
                            <div className="uaf-muted" style={{ fontSize: 11, marginTop: 4 }}>
                              {v.rows!.slice(0, 3).map((r: any) => r.title).join(" · ")}
                              {v.rows!.length > 3 && ` +${v.rows!.length - 3} more`}
                            </div>
                          )}
                        </td>
                        <td className="uaf-mono uaf-muted">{p.weight ?? "—"}</td>
                        <td style={{ width: 110 }}>
                          {p.data_source === "AUTHORITY" ? (
                            <span className="uaf-muted">authority</span>
                          ) : (
                            <input
                              className="uaf-input uaf-mono" type="number" step="any" min={0}
                              style={{ height: 32 }} disabled={!editable}
                              value={(isMoney ? v.amount_million : v.number) ?? ""}
                              onChange={(e) => setVal(p.id, isMoney
                                ? { amount_million: e.target.value || null }
                                : { number: e.target.value || null })}
                            />
                          )}
                        </td>
                        <td className="uaf-mono">{pscore(p.key)?.claimed?.toFixed(2) ?? "—"}</td>
                        <td style={{ width: 110 }}>
                          {reviewer ? (
                            <input
                              className="uaf-input uaf-mono" type="number" step="any" min={0}
                              style={{ height: 32 }}
                              value={v.verified_score ?? ""}
                              placeholder={pscore(p.key)?.claimed?.toFixed(1)}
                              onChange={(e) => setVal(p.id, { verified_score: e.target.value || null })}
                            />
                          ) : (
                            <span className="uaf-mono uaf-muted">{pscore(p.key)?.verified?.toFixed(2) ?? "—"}</span>
                          )}
                        </td>
                        <td>
                          {p.data_source === "ACTIVITY" && (
                            <span className={`uaf-status ${prefilled ? "uaf-status-verified" : ""}`}>
                              {prefilled ? "prefilled" : "auto"}
                            </span>
                          )}
                          {p.data_source === "MANUAL" && <span className="uaf-muted">manual</span>}
                          {p.data_source === "AUTHORITY" && <span className="uaf-muted">{p.verifier_role}</span>}
                        </td>
                        <td style={{ minWidth: 140 }}>
                          {(v.evidence ?? []).map((ev) => (
                            <a key={ev.file_id} className="uaf-status uaf-status-verified"
                              style={{ display: "block", marginBottom: 4, textDecoration: "none" }}
                              href={`/api/v1/evidence/files/${ev.file_id}/download`}
                              title={`sha256 ${ev.sha256 ?? ""}`}>
                              ⤓ {ev.name.length > 22 ? ev.name.slice(0, 20) + "…" : ev.name}
                            </a>
                          ))}
                          {(editable || reviewer) && p.requires_evidence !== false && (
                            <label className="uaf-button uaf-button-secondary uaf-btn--compact" style={{ cursor: "pointer" }}>
                              attach
                              <input type="file" hidden
                                onChange={(e) => e.target.files?.[0] && uploadEvidence(p.id, e.target.files[0])} />
                            </label>
                          )}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </Panel>
        )}

        {/* ---------- reviewer: pen picture ---------- */}
        {reviewer && cat === "G" && (
          <Panel title={`Pen picture — ${penKey} (confidential)`} badge={<span className="uaf-status uaf-status-pending">authority only</span>} padded>
            <div style={{ display: "flex", gap: 12, alignItems: "flex-end", flexWrap: "wrap" }}>
              <div className="uaf-field" style={{ width: 140 }}>
                <label>Marks (0–10)</label>
                <input className="uaf-input uaf-mono" type="number" step="any" min={0} max={10}
                  value={pen.marks} onChange={(e) => setPen({ ...pen, marks: e.target.value })} />
              </div>
              <div className="uaf-field" style={{ flex: 1, minWidth: 280 }}>
                <label>Comments</label>
                <input className="uaf-input" value={pen.comments}
                  onChange={(e) => setPen({ ...pen, comments: e.target.value })}
                  placeholder="Overall assessment — teaching, research, conduct…" />
              </div>
              <button className="uaf-button uaf-button-primary" onClick={savePen} disabled={!pen.marks}>Save pen picture</button>
            </div>
          </Panel>
        )}

        <div className="uaf-actions" style={{ marginTop: 20 }}>
          {msg && <span className="uaf-alert" style={{ padding: "8px 14px" }}>{msg}</span>}
          {editable && (
            <>
              <button className="uaf-button uaf-button-secondary" onClick={save} disabled={saving}>
                {saving ? "Saving…" : "Save draft"}
              </button>
              <button className="uaf-button uaf-button-secondary" onClick={prefill} disabled={saving}>
                Prefill from verified records
              </button>
              <button className="uaf-button uaf-button-primary" onClick={submit}>Submit to HoD</button>
            </>
          )}
          {sar && (
            <a className="uaf-button uaf-button-secondary" href={`/api/v1/sar/sars/${sar.id}/dossier`}>
              ⤓ Dossier PDF
            </a>
          )}
          {sar && !reviewer && ["LOCKED", "RETURNED", "DISQUALIFIED"].includes(sar.status) && (
            <>
              <button className="uaf-button uaf-button-secondary" onClick={requestReopen}>Request reopen</button>
              <button className="uaf-button uaf-button-secondary" onClick={fileGrievance}>File grievance</button>
            </>
          )}
          {reviewer && (
            <>
              <button className="uaf-button uaf-button-secondary" onClick={saveVerified} disabled={saving}>
                {saving ? "Saving…" : "Save verified scores"}
              </button>
              {(task.allowed_actions ?? []).map((a: string) => (
                <button key={a} className={`uaf-button ${a === "RETURN" || a === "REJECT" ? "uaf-button-secondary" : "uaf-button-primary"}`}
                  disabled={acting} onClick={() => actOnTask(a)}>
                  {a.charAt(0) + a.slice(1).toLowerCase()}
                </button>
              ))}
            </>
          )}
        </div>

        {/* ---------- 5-year performance track ---------- */}
        {sar?.track?.length > 0 && (
          <Panel title="Performance track — last 5 years" badge={<span className="uaf-status">locked SARs + legacy</span>} padded>
            <div style={{ display: "flex", gap: 18, alignItems: "flex-end" }}>
              {[...sar.track].sort((a: any, b: any) => a.year - b.year).map((t: any) => (
                <div key={t.year} style={{ textAlign: "center" }}>
                  <div className="uaf-mono" style={{ fontSize: 20, fontWeight: 600 }}>
                    {Number(t.total_marks).toFixed(0)}
                  </div>
                  <div className="uaf-progress" style={{ width: 56, marginTop: 6 }}>
                    <span style={{ width: `${Math.min(100, Number(t.total_marks))}%` }} />
                  </div>
                  <div className="uaf-muted uaf-mono" style={{ fontSize: 11, marginTop: 4 }}>
                    {t.year}{t.source === "LEGACY" ? " · legacy" : ""}
                  </div>
                </div>
              ))}
            </div>
          </Panel>
        )}
      </section>
    </>
  );
}

export default function SAR() {
  return (
    <Suspense fallback={null}>
      <SARPage />
    </Suspense>
  );
}
