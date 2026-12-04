"use client";

import { useEffect, useState } from "react";

import { api } from "@/lib/api";
import type { Register } from "@/lib/registers";

/** Shared ORIC register entry form — fields grid + save/cancel actions.
 * Wrap in your own container; pass form state up via setForm. */
export function RegisterForm({ reg, form, setForm, onSave, onCancel, busy }: {
  reg: Register;
  form: Record<string, any>;
  setForm: (f: Record<string, any>) => void;
  onSave: (evidenceFile?: File | null) => void;
  onCancel: () => void;
  busy?: boolean;
}) {
  const [publications, setPublications] = useState<any[]>([]);
  const [relationOptions, setRelationOptions] = useState<Record<string, any[]>>({});
  const [evidenceFile, setEvidenceFile] = useState<File | null>(null);
  const needsPublicationPicker = reg.fields.some((f) => f.name === "student_article");
  useEffect(() => {
    if (!needsPublicationPicker) return;
    api<any>("/v1/oric/publications?page_size=100")
      .then((d) => setPublications(d.results ?? []))
      .catch(() => setPublications([]));
  }, [needsPublicationPicker]);

  useEffect(() => {
    const sources: Record<string, [string, (x: any) => string]> = {
      teaching_assignment: ["/v1/oric/teaching?page_size=100", (x) => `${x.course_code} — ${x.course_title} (${x.term} ${x.year})`],
      course_file: ["/v1/oric/coursefiles?page_size=100", (x) => `${x.program || "Course file"} — ${x.term || ""} ${x.year || ""}`],
      course: ["/v1/org/courses?page_size=200", (x) => `${x.code} — ${x.title}`],
      academic_program: ["/v1/org/programs?page_size=200", (x) => `${x.name} (${x.code})`],
      plo: ["/v1/org/plos?page_size=200", (x) => `${x.program_name || "Program"} ${x.code}: ${String(x.description || "").slice(0, 70)}`],
    };
    for (const field of reg.fields) {
      const source = sources[field.name];
      if (!source || relationOptions[field.name]) continue;
      api<any>(source[0])
        .then((d) => setRelationOptions((cur) => ({ ...cur, [field.name]: (d.results ?? []).map((x: any) => ({ id: x.id, label: source[1](x) })) })))
        .catch(() => {});
    }
  }, [reg, relationOptions]);

  return (
    <>
      <div className="um-grid um-grid-3">
        {reg.fields.map((f) => (
          <div className="um-field" key={f.name}>
            <label>{f.label}</label>
            {["teaching_assignment", "course_file", "course", "academic_program", "plo"].includes(f.name) ? (
              <select className="um-input" value={form[f.name] ?? ""}
                onChange={(e) => setForm({ ...form, [f.name]: e.target.value })}>
                <option value="">—</option>
                {(relationOptions[f.name] ?? []).map((x) => <option key={x.id} value={x.id}>{x.label}</option>)}
              </select>
            ) : f.type === "bool" ? (
              <input type="checkbox" checked={!!form[f.name]}
                onChange={(e) => setForm({ ...form, [f.name]: e.target.checked })} />
            ) : f.type === "select" ? (
              <select className="um-input" value={form[f.name] ?? ""}
                onChange={(e) => setForm({ ...form, [f.name]: e.target.value })}>
                <option value="">—</option>
                {f.name === "student_article"
                  ? publications.map((p) => (
                      <option key={p.id} value={p.id}>
                        {p.issn ? `[${p.issn}] ` : ""}{p.title} ({p.year}){p.status !== "VERIFIED" ? ` — ${p.status.toLowerCase()}` : ""}
                      </option>
                    ))
                  : relationOptions[f.name]
                    ? relationOptions[f.name].map((x) => <option key={x.id} value={x.id}>{x.label}</option>)
                    : (f.options ?? []).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
              </select>
            ) : (
              <input className="um-input" type={f.type} value={form[f.name] ?? ""}
                onChange={(e) => setForm({ ...form, [f.name]: f.type === "number" ? Number(e.target.value) : e.target.value })} />
            )}
          </div>
        ))}
      </div>
      <div className="um-field" style={{ marginTop: 12 }}>
        <label>Attach evidence file (optional, private)</label>
        <input className="um-input" type="file" onChange={(e) => setEvidenceFile(e.target.files?.[0] ?? null)} />
        <small className="um-muted">PDF/image/Office/CSV up to 10 MB. It is uploaded only after the draft is saved and linked to this record.</small>
      </div>
      <div className="um-actions" style={{ marginTop: 10 }}>
        <button className="um-button um-button-primary um-btn--compact" onClick={() => onSave(evidenceFile)} disabled={busy}>
          {busy ? "Saving…" : "Save draft"}
        </button>
        <button className="um-button um-button-secondary um-btn--compact" onClick={onCancel}>Cancel</button>
      </div>
    </>
  );
}
