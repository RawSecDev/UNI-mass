"use client";

import { useState } from "react";

import { downloadApi, textApi } from "@/lib/api";

const FORMATS = [
  ["academic", "Full CV"],
  ["compact", "Compact CV"],
  ["dossier", "Dossier CV"],
] as const;

export function CvActions({ employeeId, compact = false }: { employeeId?: string; compact?: boolean }) {
  const [format, setFormat] = useState<(typeof FORMATS)[number][0] | null>(null);
  const [html, setHtml] = useState("");
  const [loading, setLoading] = useState("");
  const [err, setErr] = useState("");

  const base = employeeId
    ? `/v1/platform/reports/cv/${employeeId}/`
    : "/v1/people/employees/me/cv";
  const url = (fmt: string, output: string) => `${base}?cv_format=${fmt}&output=${output}`;
  const label = (fmt: string) => FORMATS.find(([x]) => x === fmt)?.[1] ?? fmt;

  async function preview(fmt: (typeof FORMATS)[number][0]) {
    setErr(""); setLoading(`preview-${fmt}`); setFormat(fmt); setHtml("");
    try {
      setHtml(await textApi(url(fmt, "html")));
    } catch (e: any) {
      setErr(e.message);
      setFormat(null);
    } finally { setLoading(""); }
  }

  async function download(output: "pdf" | "docx") {
    if (!format) return;
    setErr(""); setLoading(output);
    try {
      await downloadApi(url(format, output), `faculty-cv-${format}.${output === "docx" ? "docx" : "pdf"}`);
    } catch (e: any) { setErr(e.message); } finally { setLoading(""); }
  }

  return (
    <>
      {FORMATS.map(([fmt, name]) => (
        <button key={fmt} className="um-button um-button-secondary um-btn--compact" disabled={loading === `preview-${fmt}`}
          title={`Preview ${name}`} onClick={() => preview(fmt)}>
          {loading === `preview-${fmt}` ? "…" : compact ? (fmt === "academic" ? "CV" : fmt === "compact" ? "CV-C" : "CV-D") : name}
        </button>
      ))}
      {err && <span className="um-muted" style={{ color: "var(--um-danger)" }}>{err}</span>}
      {format && (
        <div style={{ position: "fixed", inset: 0, zIndex: 1000, background: "rgba(0,0,0,.72)", display: "flex", alignItems: "center", justifyContent: "center", padding: 24 }}
          onClick={() => setFormat(null)}>
          <div className="um-card" style={{ width: "min(980px, 96vw)", height: "min(860px, 94vh)", display: "flex", flexDirection: "column", padding: 0, overflow: "hidden" }}
            onClick={(e) => e.stopPropagation()}>
            <div style={{ display: "flex", gap: 10, alignItems: "center", padding: "12px 14px", borderBottom: "1px solid var(--um-gray-300)" }}>
              <strong>{label(format)} preview</strong>
              <span className="um-muted" style={{ fontSize: 12 }}>generated live from verified datapool records</span>
              <span style={{ marginLeft: "auto", display: "flex", gap: 8 }}>
                <button className="um-button um-button-primary um-btn--compact" disabled={loading === "pdf"} onClick={() => download("pdf")}>
                  {loading === "pdf" ? "Preparing…" : "Download PDF"}
                </button>
                <button className="um-button um-button-secondary um-btn--compact" disabled={loading === "docx"} onClick={() => download("docx")}>
                  {loading === "docx" ? "Preparing…" : "Download Word"}
                </button>
                <button className="um-button um-button-secondary um-btn--compact" onClick={() => setFormat(null)}>Close</button>
              </span>
            </div>
            {html
              ? <iframe title="CV preview" srcDoc={html} style={{ width: "100%", height: "100%", border: 0, background: "white" }} />
              : <div style={{ padding: 40 }} className="um-muted">Loading preview…</div>}
          </div>
        </div>
      )}
    </>
  );
}
