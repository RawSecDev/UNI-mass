"use client";

import { Fragment, Suspense, useEffect, useMemo, useState } from "react";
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
  help_text?: string;
  group_meta?: Record<string, { title?: string; max?: string; help?: string }>;
  parameters: Param[];
};

type Evidence = { file_id?: string; name?: string; sha256?: string; url?: string; label?: string };

type Value = {
  parameter: string; number?: string | null; amount_million?: string | null;
  option_value?: string; text?: string;
  rows?: any[]; verified_score?: string | null; verifier_comment?: string;
  source?: string;
  evidence?: Evidence[];
};

const PEN_STAGE: Record<string, string> = {
  hod_review: "G1", dean_review: "G2", vc_review: "G3",
};

/** Group adjacent params sharing a label prefix before " — " into paper-style
 * sub-tables: "PhD theses produced — Supervisor/Co-supervisor/Member" becomes
 * one sub-table titled "PhD theses produced" with three role rows. */
function groupParams(params: Param[]) {
  const groups: { title: string; params: Param[] }[] = [];
  for (const p of params) {
    const prefix = p.label.includes(" — ") ? p.label.split(" — ")[0] : p.label;
    const last = groups[groups.length - 1];
    if (last && last.title === prefix) last.params.push(p);
    else groups.push({ title: prefix, params: [p] });
  }
  return groups;
}

const rowLabel = (p: Param, grouped: boolean) =>
  grouped && p.label.includes(" — ") ? p.label.split(" — ").slice(1).join(" — ") : p.label;

function isEmptyValue(v?: Value) {
  if (!v) return true;
  return (
    (v.number === undefined || v.number === null || v.number === "") &&
    (v.amount_million === undefined || v.amount_million === null || v.amount_million === "") &&
    !(v.rows?.length) && !v.option_value && !v.text && !(v.evidence?.length)
  );
}

function SARPage() {
  const params = useSearchParams();
  const reviewId = params.get("id");

  const [sars, setSars] = useState<any[]>([]);
  const [sar, setSar] = useState<any>(null);
  const [tab, setTab] = useState("A");
  const [showEmpty, setShowEmpty] = useState<Record<string, boolean>>({});
  const [draft, setDraft] = useState<Record<string, Value>>({});
  const [task, setTask] = useState<any>(null);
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
        option_value: v.option_value, text: v.text,
        rows: v.rows, verified_score: v.verified_score,
        verifier_comment: v.verifier_comment, source: v.source,
        evidence: v.evidence ?? [],
      };
    });
    setDraft(map);
  }

  const sections: Section[] = useMemo(() => sar?.template?.sections ?? [], [sar]);
  const breakdown = sar?.breakdown;
  const reviewer = !!task;
  const editable = sar && !reviewer && ["DRAFT", "RETURNED", "REOPENED"].includes(sar.status);
  const penKey = PEN_STAGE[task?.stage_key ?? ""] ?? "G";

  const pscore = (k: string) => breakdown?.params?.[k];
  const secScore = (k: string) => breakdown?.sections?.[k];

  /** Verified subtotal per section: verified ?? claimed, capped at max —
   * same rule as save_verified on the backend. */
  function verifiedSubtotal(key: string) {
    const ps = breakdown?.params ?? {};
    let sum = 0;
    for (const p of Object.values<any>(ps)) {
      if (p.section !== key) continue;
      sum += p.verified ?? p.claimed ?? 0;
    }
    const max = secScore(key)?.max;
    return max !== undefined && max !== null ? Math.min(sum, max) : sum;
  }

  const hasVerified = (breakdown?.params ?? {}) &&
    Object.values<any>(breakdown?.params ?? {}).some((p) => p.verified != null);

  function setVal(paramId: string, patch: Partial<Value>) {
    setDraft((d) => ({ ...d, [paramId]: { ...d[paramId], parameter: paramId, ...patch } }));
  }

  function acceptAllClaimed() {
    if (!sar) return;
    const ps = breakdown?.params ?? {};
    setDraft((d) => {
      const next = { ...d };
      for (const sec of sections) {
        for (const p of sec.parameters) {
          const claimed = ps[p.key]?.claimed;
          if (claimed && claimed > 0) {
            next[p.id] = { ...next[p.id], parameter: p.id, verified_score: String(claimed) };
          }
        }
      }
      return next;
    });
    setMsg("Verified scores copied from claimed — adjust where needed.");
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
    const comment = (action === "RETURN" || action === "REJECT")
      ? prompt(`${action === "RETURN" ? "Return" : "Reject"} reason (required):`) ?? ""
      : "";
    if ((action === "RETURN" || action === "REJECT") && !comment.trim()) return;
    setActing(true);
    try {
      await api(`/v1/workflow/inbox/${task.id}/act`, {
        method: "POST", body: JSON.stringify({ action, comment }),
      });
      setTask(null);
      setMsg(`${action} — moved on.`);
      await loadSar(sar.id);
    } catch (e: any) { setMsg(e.message); }
    setActing(false);
  }

  async function prefill() {
    if (!sar) return;
    setSaving(true); setMsg("");
    try {
      const r = await api<any>(`/v1/sar/sars/${sar.id}/prefill`, { method: "POST" });
      setMsg(`Prefilled ${r.created + r.updated} parameters from verified records (typed values kept).`);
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

  async function attachUrl(paramId: string) {
    if (!sar) return;
    const url = prompt(
      "Evidence link — journal page, DOI, LMS course link, conference page, NCBI accession…\n\nPaste the URL:");
    if (!url?.trim()) return;
    try {
      await api(`/v1/sar/sars/${sar.id}/evidence_url`, {
        method: "POST",
        body: JSON.stringify({ parameter: paramId, url: url.trim() }),
      });
      setMsg("Evidence link attached.");
      await loadSar(sar.id);
    } catch (e: any) { setMsg(`Link failed: ${e.message}`); }
  }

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

  function renderRow(p: Param, grouped: boolean) {
    const v = draft[p.id] ?? {};
    const isMoney = p.field_type === "MONEY_MILLION";
    const claimed = pscore(p.key)?.claimed;
    const verified = pscore(p.key)?.verified;
    const hasW = p.weight !== null && p.weight !== undefined;
    return (
      <tr key={p.id}>
        <td style={{ maxWidth: 380, paddingLeft: grouped ? 18 : undefined }}>
          {rowLabel(p, grouped)}
          {p.requires_evidence && (
            <span className="uaf-status" style={{ marginLeft: 8 }}>evidence req.</span>
          )}
          {p.rule?.note && (
            <div className="uaf-muted" style={{ fontSize: 11, marginTop: 3 }}>
              {p.rule.note}
            </div>
          )}
          {(v.rows?.length ?? 0) > 0 && (
            <div className="uaf-muted" style={{ fontSize: 11, marginTop: 4 }}>
              {v.rows!.slice(0, 3).map((r: any) => r.title).join(" · ")}
              {v.rows!.length > 3 && ` +${v.rows!.length - 3} more`}
            </div>
          )}
        </td>
        {/* wt × no = score — the paper's arithmetic, shown inline */}
        <td className="uaf-mono uaf-muted" style={{ whiteSpace: "nowrap" }}>
          {hasW ? `${Number(p.weight)} ×` : "—"}
        </td>
        <td style={{ width: 100 }}>
          {p.data_source === "AUTHORITY" ? (
            <span className="uaf-muted">authority</span>
          ) : (
            <input
              className="uaf-input uaf-mono" type="number" step="any" min={0}
              style={{ height: 32 }} disabled={!editable}
              placeholder="0"
              value={(isMoney ? v.amount_million : v.number) ?? ""}
              onChange={(e) => setVal(p.id, isMoney
                ? { amount_million: e.target.value || null }
                : { number: e.target.value || null })}
            />
          )}
        </td>
        <td className="uaf-mono" style={{ whiteSpace: "nowrap" }}>
          {claimed !== undefined && claimed !== null ? `= ${claimed.toFixed(2)}` : "= —"}
        </td>
        <td style={{ width: 100 }}>
          {reviewer ? (
            <input
              className="uaf-input uaf-mono" type="number" step="any" min={0}
              style={{ height: 32 }}
              value={v.verified_score ?? ""}
              placeholder={claimed?.toFixed(1)}
              onChange={(e) => setVal(p.id, { verified_score: e.target.value || null })}
            />
          ) : (
            <span className="uaf-mono">{verified?.toFixed(2) ?? "—"}</span>
          )}
        </td>
        <td style={{ minWidth: 110 }}>
          {(v.evidence ?? []).map((ev, i) => ev.url ? (
            <a key={`u${i}`} className="uaf-status"
              style={{ display: "block", marginBottom: 4, textDecoration: "none" }}
              href={ev.url} target="_blank" rel="noopener noreferrer"
              title={ev.url}>
              🔗 {(ev.label || ev.url).length > 20 ? (ev.label || ev.url)!.slice(0, 18) + "…" : (ev.label || ev.url)}
            </a>
          ) : (
            <a key={ev.file_id} className="uaf-status uaf-status-verified"
              style={{ display: "block", marginBottom: 4, textDecoration: "none" }}
              href={`/api/v1/evidence/files/${ev.file_id}/download`}
              title={`sha256 ${ev.sha256 ?? ""}`}>
              ⤓ {(ev.name ?? "").length > 20 ? ev.name!.slice(0, 18) + "…" : ev.name}
            </a>
          ))}
          {(editable || reviewer) && (
            <>
              <label className="uaf-button uaf-button-secondary uaf-btn--compact"
                style={{ cursor: "pointer" }} title="Attach file evidence">
                📎
                <input type="file" hidden
                  onChange={(e) => e.target.files?.[0] && uploadEvidence(p.id, e.target.files[0])} />
              </label>
              <button className="uaf-button uaf-button-secondary uaf-btn--compact"
                style={{ marginLeft: 4 }} title="Attach external link (DOI, LMS, journal page…)"
                onClick={() => attachUrl(p.id)}>
                🔗
              </button>
            </>
          )}
          {v.source === "PREFILLED" && (
            <span className="uaf-status uaf-status-verified" style={{ marginLeft: 4 }}
              title="Prefilled from ORIC-verified records">✓</span>
          )}
        </td>
      </tr>
    );
  }

  function renderSection(sec: Section) {
    const isOpen = tab === sec.key;
    const secScore_ = secScore(sec.key);
    // bucket params by sub-section band (A1/A2, F1–F4…) in template order
    const buckets: { key: string; params: Param[] }[] = [];
    for (const p of sec.parameters) {
      const g = (p.rule?.group as string) ?? "";
      const last = buckets[buckets.length - 1];
      if (last && last.key === g) last.params.push(p);
      else buckets.push({ key: g, params: [p] });
    }
    const keep = (p: Param) =>
      showEmpty[sec.key] || p.requires_evidence || !isEmptyValue(draft[p.id]);
    const hiddenCount = sec.parameters.filter((p) => !keep(p)).length;

    return (
      <Panel key={sec.key}
        title={`${sec.key} · ${sec.title}`}
        badge={
          <span className="uaf-mono" style={{ fontSize: 12 }}>
            claimed <strong>{secScore_?.claimed?.toFixed(1) ?? "0"}</strong> / {secScore_?.max ?? sec.max_marks}
            {hasVerified && <> · verified <strong>{verifiedSubtotal(sec.key).toFixed(1)}</strong></>}
          </span>
        }>
        {sec.help_text && (
          <p className="uaf-muted" style={{
            fontSize: 12, lineHeight: 1.5, margin: "2px 0 10px",
            padding: "8px 12px", borderLeft: "3px solid var(--uaf-accent, #888)",
            background: "var(--uaf-panel-alt, rgba(128,128,128,.06))", borderRadius: 4,
          }}>
            {sec.help_text}
          </p>
        )}

        {sec.key !== "G" && (
          <div>
            {buckets.map((bucket) => {
              const band = bucket.key ? sec.group_meta?.[bucket.key] : undefined;
              const bParams = bucket.params.filter(keep);
              if (!bParams.length) return null;
              const groups = groupParams(bParams);
              return (
                <div key={bucket.key || "_"} style={{ marginBottom: 14 }}>
                  {band && (
                    <>
                      <div style={{
                        display: "flex", justifyContent: "space-between", alignItems: "center",
                        padding: "10px 14px", borderRadius: 6,
                        background: "var(--uaf-panel-alt, rgba(128,128,128,.08))",
                        borderLeft: "4px solid var(--uaf-accent, #6b8e23)",
                      }}>
                        <strong style={{ fontSize: 14 }}>{bucket.key} · {band.title}</strong>
                        {band.max && <span className="uaf-badge">max {band.max}</span>}
                      </div>
                      {band.help && (
                        <p className="uaf-muted" style={{ fontSize: 12, lineHeight: 1.5, margin: "6px 4px 8px" }}>
                          {band.help}
                        </p>
                      )}
                    </>
                  )}
                  <div className="uaf-table-wrap">
                    <table className="uaf-table">
                      <thead>
                        <tr>
                          <th>Parameter</th>
                          <th style={{ width: 60 }}>Wt</th>
                          <th style={{ width: 100 }}>{sec.parameters.some((p) => p.field_type === "MONEY_MILLION") ? "No. / M Rs" : "No."}</th>
                          <th style={{ width: 80 }}>Score</th>
                          <th style={{ width: 100 }}>Verified</th>
                          <th>Evidence</th>
                        </tr>
                      </thead>
                      <tbody>
                        {groups.map((g) => (
                          <Fragment key={g.title}>
                            {g.params.length > 1 && (
                              <tr>
                                <td colSpan={6} className="uaf-muted"
                                  style={{ fontWeight: 600, fontSize: 12, paddingTop: 10, background: "transparent" }}>
                                  {g.title}
                                </td>
                              </tr>
                            )}
                            {g.params.map((p) => renderRow(p, g.params.length > 1))}
                          </Fragment>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              );
            })}
            {hiddenCount > 0 && (
              <div style={{ display: "flex", justifyContent: "center", marginTop: 10 }}>
                <button
                  className="uaf-button"
                  style={{
                    padding: "11px 26px", fontSize: 14, fontWeight: 700,
                    borderRadius: 8, letterSpacing: 0.3,
                    background: "#ffae00",
                    border: "1px solid #d98e00",
                    color: "#2a1a00",
                    boxShadow: "0 2px 8px rgba(255, 174, 0, 0.3)",
                  }}
                  onClick={() => setShowEmpty((s) => ({ ...s, [sec.key]: true }))}>
                  ▾ &nbsp;Show {hiddenCount} more parameter{hiddenCount > 1 ? "s" : ""}
                </button>
              </div>
            )}
            {showEmpty[sec.key] && hiddenCount === 0 && (
              <div style={{ display: "flex", justifyContent: "center", marginTop: 10 }}>
                <button
                  className="uaf-button"
                  style={{
                    padding: "9px 22px", fontSize: 13, fontWeight: 700,
                    borderRadius: 8,
                    background: "#ffcf5c",
                    border: "1px solid #d98e00",
                    color: "#2a1a00",
                  }}
                  onClick={() => setShowEmpty((s) => ({ ...s, [sec.key]: false }))}>
                  ▴ &nbsp;Hide empty parameters
                </button>
              </div>
            )}
          </div>
        )}

        {/* G — pen picture lives inside its own category, like the paper */}
        {sec.key === "G" && (
          <div>
            {/* G1/G2/G3 band legend — who marks what */}
            <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginBottom: 12 }}>
              {Object.entries(sec.group_meta ?? {}).map(([gk, gm]) => (
                <div key={gk} style={{
                  flex: "1 1 160px", padding: "10px 12px", borderRadius: 6,
                  background: "var(--uaf-panel-alt, rgba(128,128,128,.08))",
                  borderLeft: "3px solid var(--uaf-accent, #6b8e23)",
                }}>
                  <strong style={{ fontSize: 13 }}>{gk} · {gm.title}</strong>
                  {gm.max && <span className="uaf-badge" style={{ marginLeft: 8 }}>max {gm.max}</span>}
                  {gm.help && <div className="uaf-muted" style={{ fontSize: 11, marginTop: 4 }}>{gm.help}</div>}
                </div>
              ))}
            </div>
          {reviewer ? (
            <div style={{ padding: "8px 4px" }}>
              <p className="uaf-muted" style={{ fontSize: 12, marginBottom: 12 }}>
                Pen picture — confidential, authority only. You write <strong>{penKey}</strong> at this stage.
              </p>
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
                <button className="uaf-button uaf-button-primary" onClick={savePen} disabled={!pen.marks}>
                  Save pen picture
                </button>
              </div>
            </div>
          ) : (
            <p className="uaf-muted" style={{ padding: "8px 4px", fontSize: 12 }}>
              Category G (pen picture) is written by your authorities — HoD, Dean, VC —
              and is never visible to you. It contributes up to {secScore_?.max ?? 10} marks.
            </p>
          )}
          </div>
        )}
      </Panel>
    );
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
              {reviewer && <><br /><span className="uaf-status uaf-status-pending">{task.stage_label}</span></>}
            </>
          ) : "Loading…"
        }
      />
      <section className="uaf-section">
        {sar && (
          <>
            {/* ---------- paper header — mirrors the proforma page-1 block ---------- */}
            <Panel title="Self Assessment Report (SAR) — 2026"
              badge={<span className="uaf-badge">UAF proforma</span>} padded>
              <div style={{
                display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
                gap: "8px 24px", fontSize: 13,
              }}>
                <div><span className="uaf-muted">Name</span><br /><strong>{sar.employee_name}</strong></div>
                <div><span className="uaf-muted">P.No</span><br /><strong className="uaf-mono">{sar.p_no}</strong></div>
                <div><span className="uaf-muted">Designation</span><br /><strong>{sar.employee_designation ?? "—"}</strong></div>
                <div><span className="uaf-muted">Cadre</span><br /><strong>{sar.appointment_type ?? "—"}</strong></div>
                <div><span className="uaf-muted">Department</span><br /><strong>{sar.employee_dept ?? "—"}</strong></div>
                <div><span className="uaf-muted">Faculty</span><br /><strong>{sar.employee_faculty ?? "—"}</strong></div>
                <div><span className="uaf-muted">Reporting period</span><br /><strong>{sar.cycle_name}</strong></div>
                <div><span className="uaf-muted">Status</span><br /><StatusPill status={sar.status} /></div>
              </div>
            </Panel>

            {/* ---------- summary sheet — the paper's single A–G row ---------- */}
            <Panel title="Summary sheet" badge={
              <span className="uaf-muted" style={{ fontSize: 11 }}>
                HoD marks A · 'Good' (≥5) in G mandatory for increment ·
                wrong claims → disqualification
              </span>} padded>
              <div className="uaf-table-wrap">
                <table className="uaf-table" style={{ textAlign: "center" }}>
                  <thead>
                    <tr>
                      <th style={{ textAlign: "left" }}></th>
                      {["A", "B", "C", "D", "E", "F", "G"].map((k) => <th key={k} style={{ textAlign: "center" }}>{k}</th>)}
                      <th style={{ textAlign: "center" }}>Grand</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td style={{ textAlign: "left" }} className="uaf-muted">Self-assessment</td>
                      {["A", "B", "C", "D", "E", "F"].map((k) => (
                        <td key={k} className="uaf-mono">
                          {secScore(k)?.claimed?.toFixed(1) ?? "0"}
                          <div className="uaf-muted" style={{ fontSize: 10 }}>/ {secScore(k)?.max ?? "—"}</div>
                        </td>
                      ))}
                      <td className="uaf-mono">
                        {sar.pen_picture_total ?? "—"}
                        <div className="uaf-muted" style={{ fontSize: 10 }}>/ 10</div>
                      </td>
                      <td className="uaf-mono"><strong>{breakdown?.grand?.toFixed(1) ?? "0"}</strong>
                        <div className="uaf-muted" style={{ fontSize: 10 }}>/ 100</div></td>
                    </tr>
                    {(hasVerified || sar.total_verified != null) && (
                      <tr>
                        <td style={{ textAlign: "left" }} className="uaf-muted">Verified</td>
                        {["A", "B", "C", "D", "E", "F"].map((k) => (
                          <td key={k} className="uaf-mono">{verifiedSubtotal(k).toFixed(1)}</td>
                        ))}
                        <td className="uaf-mono">{sar.pen_picture_total ?? "—"}</td>
                        <td className="uaf-mono">
                          <strong>{sar.total_verified ?? "—"}</strong>
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
              {sar.grade_label && (
                <div style={{ marginTop: 10, fontSize: 13 }}>
                  Outcome: <strong>{sar.grade_label}</strong>
                  {sar.increment_eligible != null && <> · increment {sar.increment_eligible ? "✓" : "✗"}</>}
                  {sar.appreciation_letter && <> · appreciation letter</>}
                  {sar.extra_increment && <> · extra increment</>}
                </div>
              )}
            </Panel>

            {/* ---------- reviewer toolbar ---------- */}
            {reviewer && (
              <div className="uaf-actions" style={{ margin: "4px 0 12px" }}>
                <button className="uaf-button uaf-button-secondary" onClick={acceptAllClaimed}>
                  Accept all claimed
                </button>
                <span className="uaf-muted" style={{ fontSize: 12, alignSelf: "center" }}>
                  Verify each claimed row; blank rows hidden per section.
                </span>
              </div>
            )}

            {/* ---------- category tabs ---------- */}
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap", margin: "6px 0 16px" }}>
              {sections.map((s) => {
                const active = tab === s.key;
                const sc = secScore(s.key);
                return (
                  <button key={s.key}
                    onClick={() => setTab(s.key)}
                    style={{
                      display: "flex", alignItems: "center", gap: 9,
                      padding: "10px 16px", borderRadius: 9, cursor: "pointer",
                      fontSize: 13, fontWeight: active ? 700 : 500,
                      background: active ? "#ffae00" : "var(--uaf-panel-alt, rgba(128,128,128,.08))",
                      color: active ? "#2a1a00" : "inherit",
                      border: active ? "1.5px solid #d98e00" : "1.5px solid var(--uaf-gray-400, rgba(128,128,128,.35))",
                      boxShadow: active ? "0 2px 10px rgba(255,174,0,.35)" : "none",
                      transition: "all .15s ease",
                    }}>
                    <span style={{
                      display: "inline-flex", alignItems: "center", justifyContent: "center",
                      width: 24, height: 24, borderRadius: 6, fontWeight: 800, fontSize: 13,
                      background: active ? "#2a1a00" : "var(--uaf-gray-1000, #666)",
                      color: active ? "#ffae00" : "var(--uaf-background-100, #fff)",
                    }}>{s.key}</span>
                    <span style={{ textAlign: "left" }}>{s.title}</span>
                    <span style={{
                      fontSize: 11, fontFamily: "monospace",
                      opacity: 0.75, fontWeight: 600,
                    }}>{sc?.claimed?.toFixed(0) ?? "0"}/{sc?.max ?? s.max_marks}</span>
                  </button>
                );
              })}
            </div>

            {/* ---------- active category panel ---------- */}
            {sections.filter((s) => s.key === tab).map(renderSection)}

            {/* ---------- actions ---------- */}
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
                    <button key={a}
                      className={`uaf-button ${a === "RETURN" || a === "REJECT" ? "uaf-button-secondary" : "uaf-button-primary"}`}
                      disabled={acting} onClick={() => actOnTask(a)}>
                      {a.charAt(0) + a.slice(1).toLowerCase()}
                    </button>
                  ))}
                </>
              )}
            </div>

            {/* ---------- other SARs / years ---------- */}
            {sars.length > 1 && (
              <Panel title="Your other SARs" padded>
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                  {sars.map((s) => (
                    <a key={s.id} href={`/sar?id=${s.id}`}
                      className={`uaf-status ${s.id === sar.id ? "uaf-status-verified" : ""}`}
                      style={{ textDecoration: "none" }}>
                      {s.cycle_name} — {s.status}
                    </a>
                  ))}
                </div>
              </Panel>
            )}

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
          </>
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
