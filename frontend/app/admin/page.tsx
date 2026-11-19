"use client";

import { Hero, Panel } from "@/components/bits";
import { Topbar } from "@/components/topbar";

const GROUPS = [
  {
    name: "Organization",
    items: ["Campuses", "Faculties", "Departments / units", "Authority posts", "Assignments", "Delegations"],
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
      <Topbar />
      <Hero
        compact
        eyebrow="System administration"
        title="Admin & configuration"
        lede="Org structure, templates, routing, cycles, users — every rule is configuration, not code."
      />
      <section className="uaf-section">
        <div className="uaf-grid uaf-grid-3">
          {GROUPS.map((g) => (
            <Panel key={g.name} title={g.name} padded>
              <ul style={{ margin: 0, paddingLeft: 18, display: "grid", gap: 8 }}>
                {g.items.map((i) => (
                  <li key={i}>
                    <a href="/admin/" onClick={(e) => e.preventDefault()} className="uaf-muted" style={{ fontSize: 14 }}>
                      {i}
                    </a>
                  </li>
                ))}
              </ul>
              <div className="uaf-actions" style={{ marginTop: 18 }}>
                <a className="uaf-button uaf-button-secondary uaf-btn--compact" href="/api/docs/" target="_blank">API docs</a>
              </div>
            </Panel>
          ))}
        </div>
      </section>
    </>
  );
}
