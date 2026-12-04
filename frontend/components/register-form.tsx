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
      <div className="um-grid um-grid-3">
        {reg.fields.map((f) => (
          <div className="um-field" key={f.name}>
            <label>{f.label}</label>
            {f.type === "bool" ? (
              <input type="checkbox" checked={!!form[f.name]}
                onChange={(e) => setForm({ ...form, [f.name]: e.target.checked })} />
            ) : f.type === "select" ? (
              <select className="um-input" value={form[f.name] ?? ""}
                onChange={(e) => setForm({ ...form, [f.name]: e.target.value })}>
                <option value="">—</option>
                {f.options!.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
              </select>
            ) : (
              <input className="um-input" type={f.type} value={form[f.name] ?? ""}
                onChange={(e) => setForm({ ...form, [f.name]: f.type === "number" ? Number(e.target.value) : e.target.value })} />
            )}
          </div>
        ))}
      </div>
      <div className="um-actions" style={{ marginTop: 10 }}>
        <button className="um-button um-button-primary um-btn--compact" onClick={onSave} disabled={busy}>
          {busy ? "Saving…" : "Save draft"}
        </button>
        <button className="um-button um-button-secondary um-btn--compact" onClick={onCancel}>Cancel</button>
      </div>
    </>
  );
}
