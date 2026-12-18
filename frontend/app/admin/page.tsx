"use client";

import Link from "next/link";

import { Hero, Panel } from "@/components/bits";

const GROUPS = [
  {
    name: "Organization",
    items: ["Campuses", "Faculties", "Departments / units", "Authority posts", "Assignments", "Delegations", "Academic programs"],
  },
  {
    name: "People",
    items: ["Employees", "Bulk import (CSV)", "Claim requests", "Change requests", "Users & roles"],
  },
  {
    name: "Appraisal",
    items: ["Evaluation cycles", "Deadlines", "SAR templates", "Grade bands", "Increment rules", "Reopen requests", "Grievances"],
  },
  {
    name: "Workflow",
    items: ["Definitions & stages", "Routing rules", "All instances", "Action log", "Escalations"],
  },
  {
    name: "ORIC & evidence",
    items: ["Verification offices", "Announcements", "Funding opportunities", "Evidence files", "Audit chain"],
  },
  {
    name: "Platform",
    items: ["Branding / settings", "Email templates", "Job monitor", "API docs"],
  },
];

export default function Admin() {
  return (
    <>
      <Hero
        compact
        eyebrow="System administration"
        title="Admin & configuration"
        lede="Org structure, templates, routing, cycles, users — every rule is configuration, not code."
      />
      <section className="um-section">
        <div style={{ marginBottom: 12 }}><Link className="um-button um-button-primary um-btn--compact" href="/admin/programs">Open academic structure</Link></div>
        <div className="um-grid um-grid-3">
          {GROUPS.map((g) => (
            <Panel key={g.name} title={g.name} padded>
              <ul style={{ margin: 0, paddingLeft: 18, display: "grid", gap: 8 }}>
                {g.items.map((i) => {
                  const href = i === "Employees" ? "/admin/employees" : i === "Change requests" ? "/admin/employees#change-requests" : null;
                  return (
                    <li key={i}>
                      {href ? <Link href={href} style={{ fontSize: 14 }}>{i}</Link> : (
                        <a href="/admin/" onClick={(e) => e.preventDefault()} className="um-muted" style={{ fontSize: 14 }}>{i}</a>
                      )}
                    </li>
                  );
                })}
              </ul>
              <div className="um-actions" style={{ marginTop: 18 }}>
                <a className="um-button um-button-secondary um-btn--compact" href="/api/docs/" target="_blank">API docs</a>
              </div>
            </Panel>
          ))}
        </div>
      </section>
    </>
  );
}
