"use client";

import { useEffect, useState } from "react";

import { Hero, Panel } from "@/components/bits";
import { Topbar } from "@/components/topbar";
import { api } from "@/lib/api";

type Employee = {
  id: string;
  p_no: string;
  full_name: string;
  designation: string;
  appointment_type: string;
  bps_grade: string | null;
  org_unit_name: string;
  faculty_name: string;
  official_email: string;
  is_active: boolean;
};

export default function Directory() {
  const [items, setItems] = useState<Employee[]>([]);
  const [q, setQ] = useState("");
  const [loading, setLoading] = useState(true);
  const [err, setErr] = useState("");

  useEffect(() => {
    setLoading(true);
    const t = setTimeout(() => {
      api<any>(`/v1/people/employees/?search=${encodeURIComponent(q)}&page_size=100`)
        .then((d) => { setItems(d.results ?? d); setErr(""); })
        .catch((e) => setErr(e.message || "Could not load directory."))
        .finally(() => setLoading(false));
    }, 250);
    return () => clearTimeout(t);
  }, [q]);

  return (
    <>
      <Topbar />
      <Hero
        compact
        eyebrow="Employee directory"
        title="Directory"
        lede="People within your jurisdiction — search by name, P.No or official email."
      />
      <section className="um-section">
        <Panel
          title={`Employees (${items.length})`}
          badge={<span className="um-status">your jurisdiction</span>}
        >
          <div style={{ marginBottom: 12 }}>
            <input
              className="um-input"
              style={{ maxWidth: 380 }}
              placeholder="Search name, P.No, or email…"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              autoFocus
            />
          </div>
          {err && <p className="um-status um-status-overdue">{err}</p>}
          <div className="um-table-wrap">
            <table className="um-table">
              <thead>
                <tr>
                  <th>P.No</th><th>Name</th><th>Designation</th><th>BPS</th>
                  <th>Department</th><th>Faculty</th><th>Email</th><th>Status</th>
                </tr>
              </thead>
              <tbody>
                {items.map((e) => (
                  <tr key={e.id}>
                    <td className="um-mono">{e.p_no}</td>
                    <td><strong>{e.full_name}</strong></td>
                    <td>{e.designation}</td>
                    <td>{e.bps_grade ?? "—"}</td>
                    <td>{e.org_unit_name || "—"}</td>
                    <td>{e.faculty_name || "—"}</td>
                    <td><a href={`mailto:${e.official_email}`}>{e.official_email}</a></td>
                    <td>
                      <span className={`um-status ${e.is_active ? "um-status-verified" : "um-status-overdue"}`}>
                        {e.is_active ? "active" : "inactive"}
                      </span>
                    </td>
                  </tr>
                ))}
                {!loading && items.length === 0 && !err && (
                  <tr><td colSpan={8} className="um-muted">No employees match in your jurisdiction.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </Panel>
      </section>
    </>
  );
}
