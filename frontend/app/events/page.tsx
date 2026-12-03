"use client";

import { useEffect, useMemo, useState } from "react";

import { Hero, Panel } from "@/components/bits";
import { EvidenceChips } from "@/components/evidence-chips";
import { RegisterForm } from "@/components/register-form";
import { Topbar } from "@/components/topbar";
import { api } from "@/lib/api";
import {
  attachEvidenceUrl, removeEvidenceLink, uploadEvidenceFile,
} from "@/lib/evidence";
import { REGISTERS, SECTION_REGISTERS } from "@/lib/registers";
import type { Param, Section, Value } from "@/lib/sar-types";

const EDITABLE = ["DRAFT", "RETURNED", "REOPENED"];
const isManual = (p: Param) => !["ACTIVITY", "AUTHORITY"].includes(p.data_source ?? "MANUAL");
const regByKey = (k: string) => REGISTERS.find((r) => r.key === k)!;

function RegisterBlock({ regKey, editable, onChanged }: { regKey: string; editable: boolean; onChanged: () => void }) {
  const reg = regByKey(regKey);
  const [rows, setRows] = useState<any[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState<Record<string, any>>({});
  const [msg, setMsg] = useState("");

  const load = () =>
    api<any>(`/v1/oric/${reg.key}?page_size=100`).then((d) => setRows(d.results ?? [])).catch(() => setRows([]));
  useEffect(() => { load(); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [regKey]);

  async function create() {
    try {
      await api(`/v1/oric/${reg.key}`, { method: "POST", body: JSON.stringify(form) });
      setForm({}); setMsg("Saved as draft — add another record, or Cancel when done.");
      await load(); onChanged();
    } catch (e: any) { setMsg(e.message); }
  }
  async function call(id: string, action: string) {
    try {
      await api(`/v1/oric/${reg.key}/${id}/${action}`, { method: "POST", body: JSON.stringify({}) });
      await load(); onChanged();
    } catch (e: any) { alert(e.message); }
  }
  const cell = (r: any, col: string) => {
    const v = r[col];
    if (v === true) return "Yes"; if (v === false) return "No";
    if (v == null || v === "") return "—"; return String(v);
  };

  return (
    <div style={{ marginTop: 20, borderTop: "1px solid var(--uaf-gray-400)", paddingTop: 14 }}>
      <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 10 }}>
        <strong style={{ fontSize: 14 }}>{reg.label}</strong>
        <span className="uaf-status">{rows.length} records</span>
        {editable && !showForm && (
          <button className="uaf-button uaf-button-secondary uaf-btn--compact"
            style={{ marginLeft: "auto" }} onClick={() => setShowForm(true)}>+ Add record</button>
        )}
      </div>
      <div className="uaf-table-wrap">
        <table className="uaf-table">
          <thead>
            <tr>
              {reg.columns.filter((c) => c !== "status").map((c) => <th key={c}>{c.replace(/_/g, " ")}</th>)}
              <th>Status</th><th></th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id}>
                {reg.columns.filter((c) => c !== "status").map((c) => <td key={c}>{cell(r, c)}</td>)}
                <td><span className={`uaf-status${r.status === "VERIFIED" ? " uaf-status-verified" : ""}`}>{r.status}</span></td>
                <td>
                  {editable && ["DRAFT", "REJECTED"].includes(r.status) && (
                    <button className="uaf-button uaf-button-accent uaf-btn--compact" onClick={() => call(r.id, "submit")}>Submit</button>
                  )}
                </td>
              </tr>
            ))}
            {rows.length === 0 && (
              <tr><td colSpan={reg.columns.length + 1} className="uaf-muted">No records yet.</td></tr>
            )}
          </tbody>
        </table>
      </div>
      {msg && <p className="uaf-muted" style={{ fontSize: 12, marginTop: 6 }}>{msg}</p>}
      {showForm && (
        <div style={{ marginTop: 12, borderTop: "1px dashed var(--uaf-gray-400)", paddingTop: 12 }}>
          <RegisterForm reg={reg} form={form} setForm={setForm} onSave={create} onCancel={() => setShowForm(false)} />
        </div>
      )}
    </div>
  );
}

export default function EventsPage() {
  const [sar, setSar] = useState<any>(null);
  const [me, setMe] = useState<any>(null);
  const [noSar, setNoSar] = useState(false);
  const [breakdown, setBreakdown] = useState<any>(null);
  const [draft, setDraft] = useState<Record<string, Value>>({});
  const [tab, setTab] = useState("A");
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);

  const sections: Section[] = useMemo(() => {
    const secs = sar?.template?.sections ?? [];
    return secs.filter((s: Section) => ["A", "B", "C", "D", "E", "F"].includes(s.key))
      .sort((a: Section, b: Section) => a.key.localeCompare(b.key));
  }, [sar]);

  const isOwner = !!me && !!sar && sar.employee === me.id;
  const editable = !!sar && isOwner && EDITABLE.includes(sar.status);
  const secScore = (k: string) => breakdown?.sections?.[k];

  async function refresh(id: string, sync = true) {
    if (sync) {
      // prefill pulls VERIFIED activity records into values before scoring —
      // only needed when records may have changed, not on manual-value saves
      await api(`/v1/sar/sars/${id}/prefill`, { method: "POST", body: JSON.stringify({}) }).catch(() => {});
    }
    const [s, sc] = await Promise.all([
      api<any>(`/v1/sar/sars/${id}`),
      api<any>(`/v1/sar/sars/${id}/score`).catch(() => null),
    ]);
    setSar(s);
    const map: Record<string, Value> = {};
    (s.values ?? []).forEach((v: any) => {
      map[v.parameter] = {
        parameter: v.parameter, number: v.number, amount_million: v.amount_million,
        option_value: v.option_value, text: v.text, rows: v.rows, source: v.source,
        evidence: v.evidence ?? [],
      };
    });
    setDraft(map);
    setBreakdown(sc);
  }

  useEffect(() => {
    Promise.all([
      api<any>("/v1/people/employees/me/").catch(() => null),
      api<any>("/v1/sar/sars").catch(() => ({ results: [] })),
    ]).then(async ([emp, d]: any[]) => {
      setMe(emp);
      const list = d.results ?? [];
      // staff see every SAR in the list — Events is the owner's entry surface only
      const mine = emp ? list.filter((s: any) => s.employee === emp.id) : [];
      const target = mine.find((s: any) => EDITABLE.includes(s.status)) ?? mine[0];
      if (!target) { setNoSar(true); return; }
      // prefill is rejected server-side on non-editable SARs — don't fire it
      await refresh(target.id, EDITABLE.includes(target.status));
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function setVal(paramId: string, patch: Partial<Value>) {
    setDraft((d) => ({ ...d, [paramId]: { ...d[paramId], parameter: paramId, ...patch } }));
  }

  async function uploadEvidence(paramId: string, file: File) {
    if (!sar || !file) return;
    try {
      await uploadEvidenceFile(sar.id, paramId, file);
      setMsg(`Evidence uploaded: ${file.name}`);
      await refresh(sar.id, false);
    } catch (e: any) { setMsg(`Upload failed: ${e.message}`); }
  }

  async function attachUrl(paramId: string) {
    if (!sar) return;
    const url = prompt(
      "Evidence link — journal page, DOI, LMS course link, conference page, NCBI accession…\n\nPaste the URL:");
    if (!url?.trim()) return;
    let link = url.trim();
    if (!link.includes("://")) link = `https://${link}`;
    try {
      await attachEvidenceUrl(sar.id, paramId, link);
      setMsg("Evidence link attached.");
      await refresh(sar.id, false);
    } catch (e: any) { setMsg(`Link failed: ${e.message}`); }
  }

  async function removeEvidence(linkId: string) {
    if (!sar) return;
    if (!confirm("Remove this evidence?")) return;
    try {
      await removeEvidenceLink(sar.id, linkId);
      setMsg("Evidence removed.");
      await refresh(sar.id, false);
    } catch (e: any) { setMsg(`Remove failed: ${e.message}`); }
  }

  async function saveSection(sec: Section) {
    if (!sar) return;
    setBusy(true); setMsg("");
    try {
      const values = sec.parameters.filter(isManual).map((p) => {
        const v = draft[p.id] ?? {};
        return {
          parameter: p.id,
          number: v.number ?? null,
          amount_million: v.amount_million ?? null,
          option_value: v.option_value ?? "",
          text: v.text ?? "",
          rows: v.rows ?? [],
        };
      });
      await api(`/v1/sar/sars/${sar.id}/save_values`, {
        method: "POST", body: JSON.stringify({ values }),
      });
      setMsg("Saved — SAR proforma updated.");
      await refresh(sar.id, false);
    } catch (e: any) { setMsg(e.message); }
    setBusy(false);
  }

  const sec = sections.find((s) => s.key === tab) ?? sections[0];
  const secRegs = sec ? (SECTION_REGISTERS[sec.key] ?? []) : [];

  return (
    <>
      <Topbar />
      <Hero
        compact
        eyebrow="Appraisal data"
        title="Your activity, organized by SAR section."
        lede="Enter records and figures once — the SAR proforma auto-calculates from verified data. Only ORIC-verified records count."
      />
      <section className="uaf-section">
        {noSar && (
          <Panel title="No appraisal record" padded>
            <p className="uaf-muted">No SAR exists for your account yet. Data entry applies to faculty/staff with an appraisal cycle.</p>
          </Panel>
        )}
        {sar && (
          <>
            <div className="uaf-stepper" style={{ marginBottom: 16, flexWrap: "nowrap" }}>
              {sections.map((s) => {
                const sc = secScore(s.key);
                return (
                  <button key={s.key} className="uaf-step" data-state={tab === s.key ? "active" : "idle"}
                    onClick={() => setTab(s.key)}
                    style={{ flex: "1 1 0", minWidth: 0, padding: "8px 10px" }}>
                    <span className="uaf-step-dot" style={{ flexShrink: 0 }} />
                    <span style={{ flex: "1 1 auto", minWidth: 0, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                      {s.title}
                    </span>
                    <span className="uaf-status" style={{ marginLeft: 6, flexShrink: 0 }}>
                      {sc ? `${Number(sc.claimed).toFixed(1)}/${sc.max ?? s.max_marks ?? "—"}` : "—"}
                    </span>
                  </button>
                );
              })}
            </div>

            {sec && (
              <Panel
                title={sec.title}
                badge={<span className="uaf-status">{editable ? "editable" : sar.status.toLowerCase()}</span>}
                padded
              >
                <div className="uaf-table-wrap">
                  <table className="uaf-table">
                    <thead>
                      <tr>
                        <th style={{ maxWidth: 420 }}>Parameter</th>
                        <th style={{ width: 90 }}>Wt</th>
                        <th style={{ width: 110 }}>Value</th>
                        <th style={{ width: 90 }}>Score</th>
                        <th>Source</th>
                      </tr>
                    </thead>
                    <tbody>
                      {[...sec.parameters].sort((a, b) => a.order - b.order).map((p) => {
                        const v = draft[p.id] ?? {};
                        const isMoney = p.field_type === "MONEY_MILLION";
                        const manual = isManual(p);
                        const claimed = breakdown?.params?.[p.key]?.claimed;
                        return (
                          <tr key={p.id}>
                            <td style={{ maxWidth: 420 }}>
                              {p.label}
                              {p.requires_evidence && <span className="uaf-status" style={{ marginLeft: 8 }}>evidence</span>}
                              {p.rule?.note && <div className="uaf-muted" style={{ fontSize: 11, marginTop: 2 }}>{p.rule.note}</div>}
                              <EvidenceChips items={v.evidence} canManage={editable} onRemove={removeEvidence} />
                              {editable && (p.requires_evidence || (v.evidence?.length ?? 0) > 0) && (
                                <div style={{ display: "flex", gap: 4, marginTop: 4 }}>
                                  <label className="uaf-button uaf-button-secondary"
                                    style={{ cursor: "pointer", minHeight: 22, padding: "0 7px", fontSize: 11, lineHeight: 1 }}
                                    title="Attach file evidence">
                                    📎
                                    <input type="file" hidden
                                      onChange={(e) => e.target.files?.[0] && uploadEvidence(p.id, e.target.files[0])} />
                                  </label>
                                  <button className="uaf-button uaf-button-secondary"
                                    style={{ minHeight: 22, padding: "0 7px", fontSize: 11, lineHeight: 1 }}
                                    title="Attach external link (DOI, LMS, journal page…)"
                                    onClick={() => attachUrl(p.id)}>
                                    🔗
                                  </button>
                                </div>
                              )}
                            </td>
                            <td className="uaf-mono uaf-muted">{p.weight != null ? `${p.weight} ×` : "—"}</td>
                            <td>
                              {manual && editable ? (
                                <input
                                  className="uaf-input uaf-mono" type="number" step="any" min={0}
                                  style={{ height: 32, width: 100 }} placeholder="0"
                                  value={(isMoney ? v.amount_million : v.number) ?? ""}
                                  onChange={(e) => setVal(p.id, isMoney
                                    ? { amount_million: e.target.value || null }
                                    : { number: e.target.value || null })}
                                />
                              ) : manual ? (
                                <span className="uaf-mono">{(isMoney ? v.amount_million : v.number) ?? "—"}</span>
                              ) : (
                                <span className="uaf-muted" style={{ fontSize: 12 }}>auto</span>
                              )}
                            </td>
                            <td className="uaf-mono">{claimed != null ? `= ${Number(claimed).toFixed(2)}` : "= —"}</td>
                            <td className="uaf-muted" style={{ fontSize: 12 }}>
                              {p.data_source === "ACTIVITY" ? "verified records" : p.data_source === "AUTHORITY" ? "authority" : "manual"}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>

                {msg && <p className="uaf-muted" style={{ marginTop: 10 }}>{msg}</p>}
                <div className="uaf-actions" style={{ marginTop: 12 }}>
                  {editable && sec.parameters.some(isManual) && (
                    <button className="uaf-button uaf-button-primary uaf-btn--compact" disabled={busy} onClick={() => saveSection(sec)}>
                      {busy ? "Saving…" : "Save section → SAR"}
                    </button>
                  )}
                  {sec.key === "F" && (
                    <span className="uaf-muted" style={{ fontSize: 12 }}>
                      Derived from your posts &amp; admin assignments — nothing to enter.
                    </span>
                  )}
                </div>

                {secRegs.map((rk) => (
                  <RegisterBlock key={rk} regKey={rk} editable={editable} onChanged={() => sar && refresh(sar.id)} />
                ))}
              </Panel>
            )}
          </>
        )}
      </section>
    </>
  );
}
