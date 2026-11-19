"use client";

import { Hero, Kpi, Panel } from "@/components/bits";
import { Topbar } from "@/components/topbar";

const KINDS = [
  ["Publications", "DOI-deduped, IF bands, authorship position"],
  ["Research grants", "PI / Co-PI funding per million Rs"],
  ["Patents & IP", "certified vs submitted, main filer"],
  ["Startups", "BIC/NIC, founders, turnover"],
  ["Consultancy", "UAF-approved agreements"],
  ["Industry linkages", "MoU / LOI, national & international"],
  ["Awards", "international / national bodies"],
  ["Supervision", "PhD / MS / FYP, produced & ongoing"],
];

export default function Oric() {
  return (
    <>
      <Topbar />
      <Hero
        compact
        eyebrow="ORIC — year-round capture"
        title="Research activity, appraisal-ready."
        lede="Record once, verify once. Only verified activity feeds your SAR and KPI dashboards."
      />
      <section className="uaf-section">
        <div className="uaf-grid uaf-grid-4">
          <Kpi label="Verified items" value="0" detail="Feeds SAR automatically." />
          <Kpi label="Pending verification" value="0" detail="With verification offices." />
          <Kpi label="Rejected" value="0" detail="With reasons — fix & resubmit." />
          <Kpi label="Drafts" value="0" detail="Not yet claimed." />
        </div>
      </section>
      <section className="uaf-section">
        <div className="uaf-section-header">
          <div><h2>Activity registers</h2><p className="uaf-section-note">Every register is evidence-backed and office-verified.</p></div>
        </div>
        <div className="uaf-grid uaf-grid-4">
          {KINDS.map(([name, note]) => (
            <div className="uaf-card" key={name}>
              <span className="uaf-card-label">{name}</span>
              <span className="uaf-card-detail">{note}</span>
              <span className="uaf-actions" style={{ marginTop: "auto" }}>
                <button className="uaf-button uaf-button-secondary uaf-btn--compact">Open</button>
              </span>
            </div>
          ))}
        </div>
      </section>
    </>
  );
}
