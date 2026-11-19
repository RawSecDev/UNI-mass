"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { Hero, Panel, StatusPill } from "@/components/bits";
import { Topbar } from "@/components/topbar";
import { api } from "@/lib/api";

export default function Pending() {
  const [tasks, setTasks] = useState<any[]>([]);
  const [acting, setActing] = useState<string | null>(null);

  const load = () =>
    api<any>("/v1/workflow/inbox/?page_size=50").then((d) => setTasks(d.results ?? [])).catch(() => {});
  useEffect(() => {
    load();
  }, []);

  async function act(id: string, action: string) {
    setActing(id);
    try {
      await api(`/v1/workflow/inbox/${id}/act/`, {
        method: "POST",
        body: JSON.stringify({ action }),
      });
      await load();
    } catch (e: any) {
      alert(e.message);
    }
    setActing(null);
  }

  function aging(due?: string) {
    if (!due) return "";
    const days = Math.ceil((new Date(due).getTime() - Date.now()) / 86400000);
    if (days < 0) return <span className="uaf-status uaf-status-overdue">overdue {-days}d</span>;
    if (days <= 2) return <span className="uaf-status uaf-status-pending">due in {days}d</span>;
    return <span className="uaf-status">in {days}d</span>;
  }

  return (
    <>
      <Topbar />
      <Hero
        compact
        eyebrow="Approval workflow"
        title="My Pending"
        lede="Every item waiting on your desk. Act once — it auto-delivers to the next authority."
      />
      <section className="uaf-section">
        <Panel title={`Queue (${tasks.length})`} badge={<span className="uaf-status">my desk</span>}>
          <div className="uaf-table-wrap">
            <table className="uaf-table">
              <thead>
                <tr><th>Item</th><th>Stage</th><th>Type</th><th>Arrived</th><th>SLA</th><th>Status</th><th>Actions</th></tr>
              </thead>
              <tbody>
                {tasks.map((t) => (
                  <tr key={t.id}>
                    <td className="uaf-mono">{t.subject}</td>
                    <td>{t.stage_label}</td>
                    <td>{t.doc_type}</td>
                    <td className="uaf-muted">{t.created_at?.slice(0, 10)}</td>
                    <td>{aging(t.due_at)}</td>
                    <td><StatusPill status={t.status} /></td>
                    <td>
                      <span style={{ display: "inline-flex", gap: 8 }}>
                        <button className="uaf-button uaf-button-accent uaf-btn--compact" disabled={acting === t.id} onClick={() => act(t.id, "APPROVE")}>Approve</button>
                        <button className="uaf-button uaf-button-secondary uaf-btn--compact" disabled={acting === t.id} onClick={() => act(t.id, "VERIFY")}>Verify</button>
                        <button className="uaf-button uaf-button-secondary uaf-btn--compact" disabled={acting === t.id} onClick={() => act(t.id, "FORWARD")}>Forward</button>
                      </span>
                    </td>
                  </tr>
                ))}
                {tasks.length === 0 && (
                  <tr><td colSpan={7} className="uaf-muted">Nothing pending on your desk.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </Panel>
      </section>
      <footer className="uaf-footer">
        <span>UNI-MASS — My Pending inbox</span>
        <span className="uaf-footer-links"><Link href="/">Dashboard</Link></span>
      </footer>
    </>
  );
}
