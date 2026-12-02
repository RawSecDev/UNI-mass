// Shared ORIC activity-register definitions — used by /oric (full CRUD)
// and /events (section-organized SAR data entry).
export type Field = { name: string; label: string; type: "text" | "number" | "bool" | "select"; options?: [string, string][] };
export type Register = { key: string; model: string; label: string; fields: Field[]; columns: string[] };

export const REGISTERS: Register[] = [
  { key: "publications", model: "publication", label: "Publications", columns: ["title", "journal", "year", "impact_factor", "status"],
    fields: [
      { name: "title", label: "Title", type: "text" },
      { name: "journal", label: "Journal", type: "text" },
      { name: "year", label: "Year", type: "number" },
      { name: "impact_factor", label: "Impact factor", type: "number" },
      { name: "hec_recognized", label: "HEC recognized (no IF)", type: "bool" },
      { name: "author_position", label: "Author position", type: "select", options: [["first", "First"], ["second", "Second"], ["corresponding", "Corresponding"], ["co", "Co-author"]] },
    ] },
  { key: "grants", model: "researchgrant", label: "Research grants", columns: ["title", "funding_agency", "amount_million", "role", "year", "status"],
    fields: [
      { name: "title", label: "Title", type: "text" },
      { name: "funding_agency", label: "Funding agency", type: "text" },
      { name: "amount_million", label: "Amount (million Rs)", type: "number" },
      { name: "role", label: "Role", type: "select", options: [["PI", "PI"], ["CO_PI", "Co-PI"]] },
      { name: "status_year", label: "Status", type: "select", options: [["EARNED", "Earned"], ["ONGOING", "Ongoing"], ["COMPLETED", "Completed"]] },
      { name: "year", label: "Year", type: "number" },
    ] },
  { key: "projects", model: "project", label: "Projects", columns: ["title", "funding_agency", "year", "status"],
    fields: [
      { name: "title", label: "Title", type: "text" },
      { name: "funding_agency", label: "Funding agency", type: "text" },
      { name: "oric_screened", label: "ORIC screened", type: "bool" },
      { name: "submitted_to_funder", label: "Submitted to funder", type: "bool" },
      { name: "year", label: "Year", type: "number" },
    ] },
  { key: "patents", model: "patent", label: "Patents & IP", columns: ["title", "kind", "certified", "year", "status"],
    fields: [
      { name: "title", label: "Title", type: "text" },
      { name: "kind", label: "Kind", type: "text" },
      { name: "certified", label: "Certified (vs submitted)", type: "bool" },
      { name: "is_main_filer", label: "Main filer", type: "bool" },
      { name: "year", label: "Year", type: "number" },
    ] },
  { key: "startups", model: "startup", label: "Startups", columns: ["name", "incubator", "role", "turnover_million", "year", "status"],
    fields: [
      { name: "name", label: "Name", type: "text" },
      { name: "incubator", label: "Incubator", type: "select", options: [["BIC", "BIC"], ["NIC", "NIC"]] },
      { name: "role", label: "Role", type: "select", options: [["FOUNDER", "Founder"], ["CO_FOUNDER", "Co-founder"], ["SUPERVISOR", "Supervisor"]] },
      { name: "turnover_million", label: "Turnover (M Rs)", type: "number" },
      { name: "year", label: "Year", type: "number" },
    ] },
  { key: "awards", model: "award", label: "Awards", columns: ["title", "level", "body", "year", "status"],
    fields: [
      { name: "title", label: "Title", type: "text" },
      { name: "level", label: "Level", type: "select", options: [["INTERNATIONAL", "International"], ["NATIONAL", "National"]] },
      { name: "body", label: "Awarding body", type: "text" },
      { name: "year", label: "Year", type: "number" },
    ] },
  { key: "supervisions", model: "supervision", label: "Supervision", columns: ["student_name", "level", "role", "produced", "year", "status"],
    fields: [
      { name: "student_name", label: "Student", type: "text" },
      { name: "level", label: "Level", type: "select", options: [["PHD", "PhD"], ["MS", "MS"], ["FYP", "FYP"], ["SEMINAR", "Seminar"]] },
      { name: "role", label: "Role", type: "select", options: [["SUPERVISOR", "Supervisor"], ["CO_SUPERVISOR", "Co-supervisor"], ["MEMBER", "Member"]] },
      { name: "produced", label: "Produced (vs ongoing)", type: "bool" },
      { name: "student_published_article", label: "Student published article", type: "bool" },
      { name: "year", label: "Year", type: "number" },
    ] },
  { key: "outreach", model: "outreachactivity", label: "Outreach", columns: ["title", "kind", "international", "days", "status"],
    fields: [
      { name: "title", label: "Title", type: "text" },
      { name: "kind", label: "Kind", type: "text" },
      { name: "international", label: "International", type: "bool" },
      { name: "days", label: "Days", type: "number" },
      { name: "role", label: "Role", type: "text" },
    ] },
  { key: "consultancies", model: "consultancyagreement", label: "Consultancy", columns: ["title", "party", "amount_million", "year", "status"],
    fields: [
      { name: "title", label: "Title", type: "text" },
      { name: "party", label: "Party", type: "text" },
      { name: "amount_million", label: "Amount (M Rs)", type: "number" },
      { name: "year", label: "Year", type: "number" },
    ] },
  { key: "technologies", model: "technology", label: "Technology", columns: ["title", "kind", "year", "status"],
    fields: [
      { name: "title", label: "Title", type: "text" },
      { name: "kind", label: "Kind", type: "text" },
      { name: "year", label: "Year", type: "number" },
    ] },
  { key: "linkages", model: "industrylinkage", label: "Industry linkages", columns: ["party", "kind", "international", "year", "status"],
    fields: [
      { name: "party", label: "Party", type: "text" },
      { name: "kind", label: "Kind", type: "select", options: [["MOU", "MoU"], ["LOI", "LoI"]] },
      { name: "international", label: "International", type: "bool" },
      { name: "year", label: "Year", type: "number" },
    ] },
  { key: "disclosures", model: "inventiondisclosure", label: "Disclosures", columns: ["title", "year", "status"],
    fields: [
      { name: "title", label: "Title", type: "text" },
      { name: "year", label: "Year", type: "number" },
    ] },
];

/** Which ORIC registers feed which SAR section (A–F). F is read-only —
 * it derives from AuthorityAssignment/AdminAssignment, no records to enter. */
export const SECTION_REGISTERS: Record<string, string[]> = {
  A: ["supervisions"],
  B: ["grants", "projects", "consultancies", "awards", "linkages"],
  C: ["patents", "startups", "technologies"],
  D: ["publications"],
  E: ["outreach", "linkages"],
  F: [],
};
