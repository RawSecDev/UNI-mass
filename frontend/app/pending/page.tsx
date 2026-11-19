"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { Hero, Panel, StatusPill } from "@/components/bits";
import { Topbar } from "@/components/topbar";
import { api } from "@/lib/api";

const ACTION_STYLE: Record<string, string> = {
  APPROVE: "uaf-button-accent", VERIFY: "uaf-button-accent", SCORE: "uaf-button-primary",
  FORWARD: "uaf-button-secondary", COMMENT: "uaf-button-secondary",
  RETURN: "uaf-button-secondary", REJECT: "uaf-button-secondary",
};

export default function Pending() {
  const [tasks, setTasks] = useState<any[]>([]);
  const [acting, setActing] = useState<string | null>(null);
  const [commentFor, setCommentFor] = useState<string | null>(null);
  const [comment, setComment] = useState("");

  const load = () =>
    api<any>("/v1/workflow/inbox?page_size=50").then((d) => setTasks(d.results ?? [])).catch(() => {});
  useEffect(() => {
    load();
  }, []);

  async function act(id: string, action: string) {
    if ((action === "RETURN" || action === "REJECT") && !commentFor) {
      setCommentFor(`${id}:${action}`);
      return;
    }
    setActing(id);
    try {
      await api(`/v1/workflow/inbox/${id}/act`, {
        method: "POST",
        body: JSON.stringify({ action, comment }),
      });
      setCommentFor(null);
      setComment("");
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
                <tr><th>Subject</th><th>Stage</th><th>Type</th><th>Arrived</th><th>SLA</th><th>Actions</th></tr>
              </thead>
              <tbody>
                {tasks.map((t) => (
                  <tr key={t.id}>
                    <td>
                      <strong>{t.subject_employee?.name ?? t.subject}</strong>
                      <br />
                      <span className="uaf-muted uaf-mono" style={{ fontSize: 12 }}>
                        {t.subject_employee?.p_no ?? ""} {t.subject ?? ""}
                      </span>
                    </td>
                    <td>
                      {t.stage_label}
                      {t.on_behalf_of_name && (
                        <span className="uaf-status uaf-status-pending" style={{ marginLeft: 8 }}>
                          for {t.on_behalf_of_name}
                        </span>
                      )}
                    </td>
                    <td><StatusPill status={t.doc_type} /></td>
                    <td className="uaf-muted">{t.created_at?.slice(0, 10)}</td>
                    <td>{aging(t.due_at)}</td>
                    <td>
                      <span style={{ display: "inline-flex", gap: 6, flexWrap: "wrap" }}>
                        {t.doc_type === "SAR" && (
                          <Link className="uaf-button uaf-button-primary uaf-btn--compact" href={`/sar?id=${t.subject_id}`}>Review</Link>
                        )}
                        {(t.allowed_actions ?? []).map((a: string) => (
                          <button
                            key={a}
                            className={`uaf-button ${ACTION_STYLE[a] ?? "uaf-button-secondary"} uaf-btn--compact`}
                            disabled={acting === t.id}
                            onClick={() => act(t.id, a)}
                          >
                            {a.charAt(0) + a.slice(1).toLowerCase()}
                          </button>
                        ))}
                      </span>
                      {commentFor?.startsWith(t.id) && (
                        <div style={{ display: "flex", gap: 6, marginTop: 8 }}>
                          <input
                            className="uaf-input" style={{ height: 32, minWidth: 220 }}
                            placeholder="Reason (required)" value={comment}
                            onChange={(e) => setComment(e.target.value)}
                          />
                          <button
                            className="uaf-button uaf-button-accent uaf-btn--compact"
                            disabled={!comment || acting === t.id}
                            onClick={async () => {
                              setCommentFor(null);
                              await act(t.id, commentFor.split(":")[1]);
                            }}
                          >Confirm</button>
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
                {tasks.length === 0 && (
                  <tr><td colSpan={6} className="uaf-muted">Nothing pending on your desk.</td></tr>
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
