"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

import { api } from "@/lib/api";

export default function SarViewer() {
  const { id } = useParams<{ id: string }>();
  const [d, setD] = useState<any>(null);
  const [err, setErr] = useState("");

  useEffect(() => {
    if (!id) return;
    api<any>(`/v1/platform/reports/sars/${id}/`).then(setD).catch((e) => setErr(e.message));
  }, [id]);

  if (err) return <div className="um-page"><div className="um-card" style={{ borderColor: "var(--um-danger)", color: "var(--um-danger)" }}>{err}</div></div>;
  if (!d) return <div className="um-page"><p className="um-sub">Loading report…</p></div>;

  const fmt = (v: any) => (v && v !== "None" ? v : "—");

  return (
    <div className="um-page">
      <div className="um-pagehead">
        <div>
          <h1 className="um-h1">{d.employee} — {d.cycle}</h1>
          <p className="um-sub">
            <code>{d.p_no}</code> · {d.designation}{d.department ? ` · ${d.department}` : ""} · {d.tenant} · {d.template} · status {d.status}
          </p>
        </div>
        <Link className="um-btn" href="/platform/reports">← Reports</Link>
      </div>

      <div className="um-statgrid">
        <div className="um-stat"><strong>{fmt(d.total_claimed)}</strong><span>claimed marks</span></div>
        <div className="um-stat"><strong>{fmt(d.total_verified)}</strong><span>verified marks</span></div>
        <div className="um-stat"><strong>{d.grade_label || "—"}</strong><span>grade</span></div>
        <div className="um-stat"><strong>{d.increment_eligible == null ? "—" : d.increment_eligible ? "Yes" : "No"}</strong><span>increment eligible</span></div>
        <div className="um-stat"><strong>{d.appreciation_letter ? "Yes" : "—"}</strong><span>appreciation letter</span></div>
      </div>

      {d.sections.map((sec: any) => (
        <div className="um-card" key={sec.key}>
          <h3 className="um-h3">{sec.title}</h3>
          <table className="um-table">
            <thead><tr><th style={{ width: "42%" }}>Parameter</th><th>Value</th><th>Claimed</th><th>Verified</th><th>Source</th></tr></thead>
            <tbody>
              {sec.parameters.map((p: any) => {
                const val = p.number ?? p.option_value ?? (p.rows?.length ? `${p.rows.length} record${p.rows.length > 1 ? "s" : ""}` : null) ?? p.text;
                const empty = val == null || val === "" || val === "0" || val === "0.00";
                return (
                  <tr key={p.id} style={empty ? { opacity: 0.45 } : undefined}>
                    <td>{p.label}{p.max_marks ? <small className="um-sub"> (max {p.max_marks})</small> : null}</td>
                    <td>{val == null || val === "" ? "—" : String(val).slice(0, 90)}</td>
                    <td>{fmt(p.claimed_score)}</td>
                    <td style={{ color: p.verified_score && p.verified_score !== "None" ? "var(--um-ok)" : "inherit" }}>{fmt(p.verified_score)}</td>
                    <td><small>{p.source ?? "—"}</small></td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      ))}

      <p className="um-sub">Generated {new Date(d.updated_at).toLocaleString()} · computed from verified datapool records via {d.template}</p>
    </div>
  );
}
