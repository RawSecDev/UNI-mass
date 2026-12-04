"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

import { api } from "@/lib/api";

const REGISTER_LABELS: Record<string, string> = {
  publications: "Publications", grants: "Research grants", patents: "Patents & IP",
  supervisions: "Supervision", outreach: "Outreach activities", awards: "Awards & honors",
};
const STATUS_COLOR: Record<string, string> = {
  VERIFIED: "var(--um-ok)", CLAIMED: "var(--um-accent)", QUERIED: "var(--um-danger)", REJECTED: "var(--um-danger)",
};

export default function StaffPoolDetail() {
  const { id } = useParams<{ id: string }>();
  const [d, setD] = useState<any>(null);
  const [err, setErr] = useState("");

  useEffect(() => {
    if (!id) return;
    api<any>(`/v1/platform/staff/${id}/`).then(setD).catch((e) => setErr(e.message));
  }, [id]);

  if (err) return <div className="um-page"><div className="um-card" style={{ borderColor: "var(--um-danger)", color: "var(--um-danger)" }}>{err}</div></div>;
  if (!d) return <div className="um-page"><p className="um-sub">Loading record pool…</p></div>;

  const e = d.employee;
  const total = Object.values(d.registers as Record<string, any[]>).reduce((a, r) => a + r.length, 0);
  const verified = Object.values(d.registers as Record<string, any[]>).reduce((a, r) => a + r.filter((x) => x.status === "VERIFIED").length, 0);

  return (
    <div className="um-page">
      <div className="um-pagehead">
        <div>
          <h1 className="um-h1">{e.full_name}</h1>
          <p className="um-sub">
            <code>{e.p_no}</code> · {e.designation}{e.department ? ` · ${e.department}` : ""} · {e.tenant} · {e.email}
          </p>
        </div>
        <Link className="um-btn" href="/platform/datapool">← Data Pool</Link>
      </div>

      <div className="um-statgrid">
        <div className="um-stat"><strong>{total}</strong><span>pool rows</span></div>
        <div className="um-stat"><strong>{verified}</strong><span>verified</span></div>
        <div className="um-stat"><strong>{total ? Math.round((verified / total) * 100) : 0}%</strong><span>verification rate</span></div>
      </div>

      {Object.entries(d.registers as Record<string, any[]>).map(([key, rows]) => (
        <div className="um-card" key={key}>
          <h3 className="um-h3">{REGISTER_LABELS[key] ?? key} <span className="um-sub">({rows.length})</span></h3>
          {rows.length ? (
            <table className="um-table">
              <thead><tr><th>Record</th><th>Year</th><th>Status</th><th>Entered</th></tr></thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.id}>
                    <td>{r.title}</td>
                    <td>{r.year ?? "—"}</td>
                    <td><span style={{ color: STATUS_COLOR[r.status] ?? "inherit", fontWeight: 600 }}>{r.status}</span></td>
                    <td><small>{new Date(r.created_at).toLocaleDateString()}</small></td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : <p className="um-sub">No records in this register.</p>}
        </div>
      ))}
    </div>
  );
}
