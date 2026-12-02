"use client";

import type { Register } from "@/lib/registers";

/** Shared ORIC register entry form — fields grid + save/cancel actions.
 * Wrap in your own container; pass form state up via setForm. */
export function RegisterForm({ reg, form, setForm, onSave, onCancel, busy }: {
  reg: Register;
  form: Record<string, any>;
  setForm: (f: Record<string, any>) => void;
  onSave: () => void;
  onCancel: () => void;
  busy?: boolean;
}) {
  return (
    <>
      <div className="uaf-grid uaf-grid-3">
        {reg.fields.map((f) => (
          <div className="uaf-field" key={f.name}>
            <label>{f.label}</label>
            {f.type === "bool" ? (
              <input type="checkbox" checked={!!form[f.name]}
                onChange={(e) => setForm({ ...form, [f.name]: e.target.checked })} />
            ) : f.type === "select" ? (
              <select className="uaf-input" value={form[f.name] ?? ""}
                onChange={(e) => setForm({ ...form, [f.name]: e.target.value })}>
                <option value="">—</option>
                {f.options!.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
              </select>
            ) : (
              <input className="uaf-input" type={f.type} value={form[f.name] ?? ""}
                onChange={(e) => setForm({ ...form, [f.name]: f.type === "number" ? Number(e.target.value) : e.target.value })} />
            )}
          </div>
        ))}
      </div>
      <div className="uaf-actions" style={{ marginTop: 10 }}>
        <button className="uaf-button uaf-button-primary uaf-btn--compact" onClick={onSave} disabled={busy}>
          {busy ? "Saving…" : "Save draft"}
        </button>
        <button className="uaf-button uaf-button-secondary uaf-btn--compact" onClick={onCancel}>Cancel</button>
      </div>
    </>
  );
}
