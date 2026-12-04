"use client";

import { useEffect, useState } from "react";

import { api } from "@/lib/api";

type Quote = {
  id: string; university_name: string; contact_name: string; email: string;
  phone: string; faculty_count: number | null; message: string; status: string; created_at: string;
};

export default function QuotesPage() {
  const [quotes, setQuotes] = useState<Quote[]>([]);
  const [err, setErr] = useState("");

  const load = () =>
    api<{ results: Quote[] }>("/v1/platform/quotes/").then((r) => setQuotes(r.results)).catch((e) => setErr(e.message));
  useEffect(() => { load(); }, []);

  const patchQuote = async (id: string, status: string) => {
    await api(`/v1/platform/quotes/${id}/`, { method: "PATCH", body: JSON.stringify({ status }) }).catch(() => {});
    await load();
  };

  return (
    <div className="um-page">
      <div className="um-pagehead">
        <div>
          <h1 className="um-h1">Sales pipeline</h1>
          <p className="um-sub">Quote requests from the landing page — work them top to bottom. CLOSED usually means: provision them.</p>
        </div>
      </div>

      {err && <div className="um-card" style={{ borderColor: "var(--um-danger)", color: "var(--um-danger)" }}>{err}</div>}

      <div className="um-card">
        <table className="um-table">
          <thead><tr><th>University</th><th>Contact</th><th>Faculty</th><th>Message</th><th>Received</th><th>Status</th></tr></thead>
          <tbody>
            {quotes.map((q) => (
              <tr key={q.id}>
                <td><strong>{q.university_name}</strong></td>
                <td>{q.contact_name}<br /><small>{q.email}{q.phone ? ` · ${q.phone}` : ""}</small></td>
                <td>{q.faculty_count ?? "—"}</td>
                <td style={{ maxWidth: 260 }}><small>{q.message || "—"}</small></td>
                <td><small>{new Date(q.created_at).toLocaleDateString()}</small></td>
                <td>
                  <select className="um-input" value={q.status} onChange={(e) => patchQuote(q.id, e.target.value)}>
                    {["NEW", "CONTACTED", "NEGOTIATING", "CLOSED", "REJECTED"].map((s) => <option key={s}>{s}</option>)}
                  </select>
                </td>
              </tr>
            ))}
            {!quotes.length && <tr><td colSpan={6}>No quote requests yet — they arrive from the landing page form.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
