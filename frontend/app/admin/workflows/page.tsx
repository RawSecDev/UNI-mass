"use client";

import { useEffect, useState } from "react";

import { api } from "@/lib/api";

type Stage = {
  id?: string; key: string; label: string; order?: number;
  assignee_strategy: string; role: string; post_kind: string;
  allowed_actions: string[]; sla_days: number | null; status_hint: string;
};
type Def = {
  id: string; name: string; doc_type: string; version: number; is_active: boolean; stages: Stage[];
};

const STRATEGIES = ["SUBMITTER_AUTHORITY", "ROLE", "FIXED_USER", "AUTHORITY_OF_ORG"];
const ROLES = ["FACULTY", "HOD", "DEAN", "VC", "ORIC", "REGISTRAR", "ADMIN"];
const ACTIONS = ["APPROVE", "RETURN", "REJECT", "SCORE", "VERIFY", "COMMENT"];

const blankStage = (order: number): Stage => ({
  key: `stage_${order}`, label: "", assignee_strategy: "ROLE", role: "HOD",
  post_kind: "", allowed_actions: ["APPROVE", "RETURN"], sla_days: null, status_hint: "",
});

export default function WorkflowBuilder() {
  const [defs, setDefs] = useState<Def[]>([]);
  const [sel, setSel] = useState<Def | null>(null);
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");

  const load = () =>
    api<any>("/v1/workflow/definitions/")
      .then((r) => setDefs(r.results ?? r))
      .catch((e) => setErr(e.message));
  useEffect(() => { load(); }, []);

  const edit = (d: Def) => setSel(JSON.parse(JSON.stringify(d)));
  const setStage = (i: number, patch: Partial<Stage>) => {
    if (!sel) return;
    const stages = [...sel.stages];
    stages[i] = { ...stages[i], ...patch };
    setSel({ ...sel, stages });
  };
  const move = (i: number, dir: -1 | 1) => {
    if (!sel) return;
    const j = i + dir;
    if (j < 0 || j >= sel.stages.length) return;
    const stages = [...sel.stages];
    [stages[i], stages[j]] = [stages[j], stages[i]];
    setSel({ ...sel, stages });
  };

  const save = async () => {
    if (!sel) return;
    setErr(""); setMsg("");
    const body = {
      name: sel.name, doc_type: sel.doc_type, version: sel.version, is_active: sel.is_active,
      stages: sel.stages.map((s, i) => ({
        key: s.key || `stage_${i + 1}`, label: s.label, assignee_strategy: s.assignee_strategy,
        role: s.assignee_strategy === "ROLE" ? s.role : "", post_kind: s.post_kind || "",
        allowed_actions: s.allowed_actions, sla_days: s.sla_days || null, status_hint: s.status_hint || "",
      })),
    };
    try {
      await api(`/v1/workflow/definitions/${sel.id}/`, { method: "PATCH", body: JSON.stringify(body) });
      setMsg("Workflow saved — the new chain applies to new submissions.");
      setSel(null);
      await load();
    } catch (ex: any) { setErr(ex.message); }
  };

  const createDef = async () => {
    setErr("");
    try {
      await api("/v1/workflow/definitions/", {
        method: "POST",
        body: JSON.stringify({
          name: "New approval chain", doc_type: "GENERIC", version: 1, is_active: false,
          stages: [blankStage(1)].map((s) => ({ ...s, label: "First review" })),
        }),
      });
      await load();
    } catch (ex: any) { setErr(ex.message); }
  };

  return (
    <div className="um-page">
      <div className="um-pagehead">
        <div>
          <h1 className="um-h1">Approval chains</h1>
          <p className="um-sub">Design who approves what, in which order — per document type. Changes apply to new submissions.</p>
        </div>
        <button className="um-btn um-btn-primary" onClick={createDef}>New chain</button>
      </div>

      {err && <div className="um-card" style={{ borderColor: "var(--um-danger)", color: "var(--um-danger)" }}>{err}</div>}
      {msg && <div className="um-card" style={{ borderColor: "var(--um-ok)", color: "var(--um-ok)" }}>{msg}</div>}

      {!sel && (
        <div className="um-card">
          <table className="um-table">
            <thead><tr><th>Name</th><th>Document</th><th>Version</th><th>Stages</th><th>Active</th><th></th></tr></thead>
            <tbody>
              {defs.map((d) => (
                <tr key={d.id}>
                  <td><strong>{d.name}</strong></td>
                  <td><code>{d.doc_type}</code></td>
                  <td>v{d.version}</td>
                  <td>{d.stages.map((s) => s.label || s.key).join(" → ")}</td>
                  <td>{d.is_active ? "✓" : "—"}</td>
                  <td><button className="um-btn" onClick={() => edit(d)}>Edit chain</button></td>
                </tr>
              ))}
              {!defs.length && <tr><td colSpan={6}>No chains defined yet — create the first one.</td></tr>}
            </tbody>
          </table>
        </div>
      )}

      {sel && (
        <div className="um-card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
            <input className="um-input" style={{ maxWidth: 320, fontWeight: 600 }} value={sel.name}
              onChange={(e) => setSel({ ...sel, name: e.target.value })} />
            <label style={{ display: "flex", gap: 6, alignItems: "center", fontSize: 14 }}>
              <input type="checkbox" checked={sel.is_active} onChange={(e) => setSel({ ...sel, is_active: e.target.checked })} />
              Active
            </label>
          </div>

          <p className="um-sub">Stages execute top-to-bottom. Each row is one approval step.</p>
          {sel.stages.map((s, i) => (
            <div className="um-stage-row" key={i}>
              <span className="um-stage-num">{i + 1}</span>
              <input className="um-input" placeholder="Stage label (e.g. HoD review)" value={s.label}
                onChange={(e) => setStage(i, { label: e.target.value })} />
              <select className="um-input" value={s.assignee_strategy}
                onChange={(e) => setStage(i, { assignee_strategy: e.target.value })}>
                {STRATEGIES.map((x) => <option key={x}>{x}</option>)}
              </select>
              {s.assignee_strategy === "ROLE" ? (
                <select className="um-input" value={s.role} onChange={(e) => setStage(i, { role: e.target.value })}>
                  {ROLES.map((x) => <option key={x}>{x}</option>)}
                </select>
              ) : (
                <input className="um-input" placeholder="post kind (if authority)" value={s.post_kind}
                  onChange={(e) => setStage(i, { post_kind: e.target.value })} />
              )}
              <span style={{ whiteSpace: "nowrap" }}>
                <button className="um-btn" title="Move up" onClick={() => move(i, -1)}>↑</button>{" "}
                <button className="um-btn" title="Move down" onClick={() => move(i, 1)}>↓</button>{" "}
                <button className="um-btn" title="Remove stage"
                  onClick={() => setSel({ ...sel, stages: sel.stages.filter((_, j) => j !== i) })}>✕</button>
              </span>
              <div style={{ gridColumn: "2 / -1", display: "flex", gap: 12, flexWrap: "wrap", fontSize: 13 }}>
                {ACTIONS.map((a) => (
                  <label key={a} style={{ display: "flex", gap: 4, alignItems: "center" }}>
                    <input type="checkbox" checked={s.allowed_actions.includes(a)}
                      onChange={(e) => setStage(i, {
                        allowed_actions: e.target.checked
                          ? [...s.allowed_actions, a]
                          : s.allowed_actions.filter((x) => x !== a),
                      })} />
                    {a.toLowerCase()}
                  </label>
                ))}
                <label style={{ display: "flex", gap: 4, alignItems: "center" }}>
                  SLA days:
                  <input className="um-input" type="number" style={{ width: 64 }} value={s.sla_days ?? ""}
                    onChange={(e) => setStage(i, { sla_days: e.target.value ? Number(e.target.value) : null })} />
                </label>
              </div>
            </div>
          ))}

          <div style={{ display: "flex", gap: 8, marginTop: 12 }}>
            <button className="um-btn" onClick={() => setSel({ ...sel, stages: [...sel.stages, blankStage(sel.stages.length + 1)] })}>
              + Add stage
            </button>
            <button className="um-btn um-btn-primary" onClick={save}>Save chain</button>
            <button className="um-btn" onClick={() => setSel(null)}>Cancel</button>
          </div>
        </div>
      )}
    </div>
  );
}
