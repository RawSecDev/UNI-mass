# UNI-MASS — Product Blueprint
### University Management, Appraisal & Services Suite

**Document purpose:** Complete product + technical blueprint for a greenfield build. Written for review/analysis — every decision is stated with rationale and marked where it is a *proposal* vs *confirmed*.

**Origin:** Pivot from a previously built tender-response system (`uaf_suite`, ~80 data models, working). The code and domain design from that build are our assets — this project ports/reuses them under a new product, new brand, our own terms.

---

## 1. Vision

> A fully paperless university operations platform. Every form is digital, every record lives in
> one database, and nothing is ever typed twice. A faculty member fills their profile once;
> every downstream form auto-fills from it. Submitting anything starts a routed digital chain
> through the institutional hierarchy — each authority sees a "My Pending" inbox, acts, and
> the item auto-delivers to the next desk. Approvals, scores, pen pictures, evidence files and
> final locked snapshots are all permanent, auditable digital records. Zero paper.

**Five product pillars:**

| # | Pillar | Description |
|---|--------|-------------|
| 1 | **Identity** | One verified account per person, claimed against the institution's own master records. No duplicate/self-invented identities. |
| 2 | **Single Source of Truth** | Profile, activities, qualifications, evidence entered once. Provenance tracked (source, validator, timestamp). All forms prefill from it. |
| 3 | **Pending-Inbox Workflow** | Configurable approval chains (e.g. Faculty → HoD → Dean → ORIC → VC). Every authority gets a queue; acting forwards the item automatically. Delegation, escalation, SLAs. |
| 4 | **Paperless Evidence** | Private document repository: versioned, hash-audited, tagged to the record it supports. Immutable snapshots at final approval. |
| 5 | **ERP Underneath** | HR, payroll, accounts, assets, procurement — the institution runs on one platform, not just appraisals. |

## 2. Market & Competition (researched)

### Global — the category is proven:
| Product | Scale | Notes |
|---|---|---|
| **Interfolio** (Elsevier) | 400+ institutions | Faculty Activity Reporting + review/promotion/tenure workflows. Market leader. Expensive SaaS, US-centric. |
| **Watermark Faculty Success** | 400+ institutions | Same category (annual review cycles). |
| **Softdocs/Laserfiche/DocuSign** | Elon Univ: 80+ digital workflows; AUC Cairo: 1M+ records; UC Boulder: $823K/yr saved paperless | Generic paperless platforms — no education-domain appraisal engine. |

### Pakistan — the gap is real:
| Institution | Reality |
|---|---|
| NUST | Built in-house Odoo module ("AAR") for annual appraisal — closest precedent, internal only. |
| UCMS (univcore.com) | Pakistani university platform w/ ORIC analytics — proves market demand. |
| IBA | PeopleSoft ERP + scattered portals. |
| Most public universities | Paper files, Excel, or obsolete per-university web forms. |

**Our positioning:** "Interfolio for Pakistan + ERP + laboratory management — open-source stack, no per-seat fees, source-available, on-prem or hosted." No competitor offers SAR/ORIC/labs/ERP as one product at an affordable price for Pakistani/SAARC universities.

## 3. Users, Roles & Hierarchy

**Primary hierarchy (configurable — any chain possible):**

```
Faculty Member → HoD → Dean → ORIC → Vice Chancellor
                      └→ Registrar/HR (parallel viewers/verifiers)
```

**Roles:**

| Role | Sees/Does |
|---|---|
| Faculty / University Staff | Profile, file activities+evidence, file SAR, track status, view own history |
| HoD / Chairman | Verify dept records, mark Category A, write pen picture G1, forward |
| Dean | Verify category scores, pen picture G2, forward |
| ORIC Officer | Verify research/innovation claims year-round; ORIC dashboards |
| Principal (sub-campus) | Pen picture portion for constituent colleges |
| Vice Chancellor | Final review, pen picture G3, lock SAR |
| Registrar / HR | Employee records, provisioning, monitoring |
| UAF/System Administrator | Config: org structure, templates, routing, users, cycles |
| Finance Officer | Lab invoices, payments, reconciliation |
| Lab Admin/Manager/Technician | Instruments, bookings, samples, reports |
| Lab Client (external) | Public signup → book tests → pay → download reports |
| Auditor | Read-only everything + audit trail |

## 4. Complete Feature Set

### 4.1 Identity & Onboarding
- Claim-based signup: user provides P.No/CNIC/email → OTP → account linked to master employee record. Rejects self-invented identities.
- External lab clients: open signup → email verification → portal.
- Admin bulk provisioning (CSV import → invites → provisioning log).
- Activate/deactivate with logging; 2FA (OTP app + email); SSO option later.
- Master-database sync (integration layer pulls authoritative employee records).

### 4.2 Employee / Faculty Profile (single source of truth)
Fields derived from real university records (salary slip analysis):

```
P.No · Name · Designation · BPS/TTS (Regular/Probation/Tenured/TTS)
CNIC · NTN · Department/Institute/Centre · Faculty · Sub-Campus
Date of Birth · Date of Joining · Retirement/Contract Expiry
Length of Service (computed) · VPF/ECR Nos · Email · Cell · Bank A/c
+ child tables: Qualifications, Experience, Trainings, Additional Charges
```

**Profile completion wizard:** stepper (Bio → Qualifications → Experience → Contact → Bank) with progress % — the first UX of "fill once".

### 4.3 Dynamic Form Engine
- Configuration-driven form builder: sections → parameters → field types, weights, caps, visibility rules.
- Template auto-association by: Faculty/Campus + Designation + Employment type + Additional charge.
- Every form = versioned template (next cycle can differ).
- Draft autosave, section checklist, submit-lock.

### 4.4 Universal Prefill Engine *(the "never type twice" promise)*
- Every form field declares its data source (profile field / activity record / computed).
- On form open: fill all known data, mark "prefilled — verified" vs "needs input".
- User only enters missing data + attaches evidence.
- Claimed vs verified values tracked separately.

### 4.5 Workflow Engine — "My Pending" *(the heart)*
- Configurable routing chains per document type & per employee category (the 6 UAF chains are just config rows).
- **My Pending inbox**: per-authority queue, count badges, aging colors, one-click act.
- Actions: Approve / Verify / Score / Comment / Return-with-reason / Forward.
- Delegation & officiating authority when post vacant/holder absent.
- Escalation: deadline lapse → notify next authority + admin; reminders before deadlines.
- Every transition: actor, timestamp, comment, hash → audit trail.
- Re-routing by admin with recorded reason.
- E-sign / approval stamp on each action.

### 4.6 Evidence Repository
- Private files only (no public URLs) — authorization-checked download endpoint.
- Versioned attachments, tagged to records, hash audit chain.
- File types: PDF preferred; size limits; virus-scan hook (later).

### 4.7 SAR Engine (annual Self-Assessment Report)
Real reference implementation: **UAF SAR-2026 proforma** (7 science faculties variant; second variant exists for Arts/Humanities/Social Sciences):

```
Header: name/designation/type(BPS·TTS)/dept/faculty/period/email/cell — ALL prefilled
Category A Academics (40): A1 teaching = credit-hrs ratio×18 + LMS/OBE course file(5) + student eval(2);
        A2 supervision(15): PhD/MS theses × role weights (Sup/Co/Member) + FYP
Category B Research/Consultancy (15): PI/Co-PI funding per million, ORIC-screened, consultancy, MoUs, awards
Category C Patents/Technology (7): BIC startups, certified patents/varieties, NCBI, policy briefs
Category D Publications (13): impact-factor bands (≥4/2–4/<2/non-IF) × authorship position + books/chapters
Category E Outreach (5): events intl/nat × organizer/member, editor, media, linkages — per-item caps
Category F University Services (10): admin posts tiered (Dean 8→co-advisor 2), dept assignments
Category G Pen Picture (10): G1 HoD 5 (constituent: Chair 2+Principal 3) + G2 Dean 3 + G3 VC 2
```

**Engine requirements proven by this form:**
- Per-parameter weight × count scoring, per-parameter caps, category sub-totals
- Claimed vs **verified** scores (Dean verifies column)
- Conditional rules: dept exceptions (Math&Stat B↔E swap), 1st/2nd-year proportionate weighting, rank-based pen-picture assignees, constituent-college splits
- Grade bands + increment thresholds (BPS 50/55/60/65; TTS 60/70/75/80); appreciation ≥80/85; double increment ≥90/95
- 5-year performance track; immutable final snapshot; reopen-with-reason → new version
- Wrong-claim disqualification flag; deadlines (Faculty≤Jan10→HoD≤Jan20→Dean≤Jan31) as cycle config
- One-click official SAR PDF dossier (7-page proforma render)

**Prefill mapping:** B←grants/projects/consultancy, C←patents/startups/technology, D←publications(dedup by DOI/title), E←outreach activities, F←authority assignments, A2←supervision records, A1←teaching load (needs source: manual claim + HoD verify, or LMS sync later), G←authority-written.

### 4.8 ORIC Module
- Year-round activity capture: publications (DOI dedup), grants/projects + financials, patents/IP, technology/commercialization, startups+founders, industry linkages, awards, supervision, training, consultancy agreements, invention disclosures, non-teaching staff records.
- Verification offices per category (config map) → verify/reject with reason → only verified feeds SAR/KPIs.
- KPI dashboards; HEC/PHEC/ranking(THE/QS) data extracts; auto-structured annexures.
- Announcements + funding opportunities → in-app notifications.

### 4.9 Laboratory Module (optional add-on)
- Public test catalog + slot booking; client portal; sample lifecycle tracking; invoices + payment gateway (pluggable: 1-Link/PSID/bank); online test reports + public verification page; instrument inventory + bulk upload; breakdown tickets; preventive maintenance schedules/tasks; vendor performance; training courses → registration → certificates.

### 4.10 ERP Module
- HR: attendance, leave, payroll (the salary slip structure proves payslip gen), recruitment optional
- Accounts: GL, invoicing, expense claims, budget vs actual
- Assets/inventory + procurement
- **Implementation path: integrate ERPNext** (same stack) rather than hand-build — see §6.

### 4.11 Notifications
- In-app + email on: submission received, item landed in my queue, acted upon, returned-with-reason, deadline approaching, deadline lapsed, cycle opened/closed, announcements, funding calls.

### 4.12 Analytics & Reporting
- Per-role dashboards (faculty/authority/ORIC/admin/finance/lab)
- 10–15 built-in reports: provisioning status, SAR cycle status, pending-by-authority, faculty activity summary, ORIC KPIs, lab revenue/utilization/turnaround/SLA, payment reconciliation
- Extractable (CSV/XLSX) + PDF dossiers

### 4.13 Academic Information Module
- Programs, admission/enrollment/graduate aggregates, differently-abled support summaries — reporting-level data (NOT a student system; student lifecycle is a separate future product line).

### 4.14 Integration & Migration Layer
- REST API-first (every entity), webhook/outbound endpoints, master-DB sync schedule
- Legacy import batches (old SARs, pen pictures, instruments) — client team runs imports
- Standard-format export always available (no lock-in — selling point)

## 5. Data Model Summary (~85 entities, grouped)

- **Core:** User(link), Employee Profile(+Qualification/Experience children), Campus, Faculty, Department, Academic Year, Authority Assignment, Account Claim Request, Provisioning Log, Evidence File, Evidence Link, Hash Audit Entry, Verification Request, Verification Office Map, Announcement, Funding Opportunity, Settings
- **SAR:** Evaluation Cycle, Cycle Rule, Template, Section, Parameter, Grade Band, Faculty SAR, SAR Value, Stage Record, Pen Picture, Snapshot, Reopen Request, Routing Matrix, Route Stage, Routing Log
- **ORIC:** Publication(+Author), Research Grant(+Investigator), Research Project, Patent(+Inventor), Technology, Startup(+Founder), Industry Linkage, Award, Supervision, Training Activity, Consultancy Agreement, Invention Disclosure, Non-Teaching Staff, Academic Program, Admission/Enrollment/Graduate/Accessibility/Academic Aggregates, External Report Extract
- **Lab:** Facility, Instrument Category, Scientific Instrument, Usage Log, Test Catalog Item, Test Booking, Lab Sample(+Status Log), Test Report, Lab Client(+Registration), Lab Invoice, Payment(+Callback Log), Revenue Summary, Breakdown Ticket, Maintenance Schedule/Task, Vendor, Training Course/Registration/Certificate
- **Integration:** Endpoint, Master Sync Log, Legacy Import Batch
- **ERP:** provided by ERPNext (Employee, Payroll Entry, Leave, Attendance, GL, Asset, Purchase…)

## 6. Architecture — Options & Recommendation

### Option A — Frappe + ERPNext + Custom Portal ⭐ RECOMMENDED
```
Backend:  Frappe Framework (MIT) — models, workflow, perms, API, reports, jobs free
ERP:      ERPNext (GPLv3, same bench/DB) — HR/payroll/accounts/assets
Frontend: Custom branded portal (our www pages → Vue later) for end users;
          Frappe Desk restricted to admin/config roles
Deploy:   Docker compose — app + MariaDB + Redis×3 + nginx; multi-site per client
```
**Why:** workflow engine + permissions + auto-API + reports + 2FA + private files + scheduled jobs = free; ERPNext gives the whole ERP module instead of a 2-yr build; multi-site = multi-tenant SaaS out of the box; we ALREADY have ~80% of the domain built on it (port = days not months); metadata config = cheap per-university customization.
**Cost of this choice:** Desk UI is generic-looking (mitigated: branded portal for users); GPL boundary — our app can stay proprietary since Frappe is MIT (ERPNext is GPLv3 — fine, we distribute/integrate, not modify).

### Option B — Django + DRF + Celery + React/Vue admin
Fully custom, no Frappe feel. Django Admin covers CRUD basics. Must hand-build: workflow engine, per-model APIs, reports/PDF, field-level perms, private files, job scheduler, multi-tenancy, and ERP. **Est. +4–7 months vs Option A**, and still no ERP.

### Option C — FastAPI + full custom frontend
Maximum polish, maximum cost — every admin screen hand-built. Only justified if UX itself is the product. **Not recommended now.**

**Recommendation: Option A.** Greenfield ≠ rewrite; the prior codebase ports as the seed. Claude is invited to challenge this specifically — it's the highest-impact decision.

## 7. UX/UI Plan
- **End users see a branded portal only** (faculty inbox, wizards, status trackers) — Geist font, clean cards, progress indicators, mobile-responsive → PWA later.
- **Admin/config users use Frappe Desk** (workspace-organized) — they don't need polish, they need power.
- Product name/logo/theme configurable per deployment (white-label ready).

## 8. Phased Plan & Deliverables

| Phase | Scope | Deliverable |
|---|---|---|
| **0 Foundation** | Repo, bench, Docker dev stack, branding, settings | Running skeleton, CI |
| **1 Identity & People** | Claim signup, profiles+wizard, org model, authority engine, bulk import, master sync stub | Users onboard & verified |
| **2 Form Engine + Prefill** | Config-driven forms, universal prefill, autosave, e-sign | Any form creatable w/o code |
| **3 Workflow Inbox** | Routing engine, My-Pending inbox, delegation, escalation, notifications, portal UI polish | Digital chain works end-to-end |
| **4 SAR** | Cycles, templates, encode SAR-2026 real proforma as seed, scoring, pen pics, snapshot, dossier PDF | Flagship demo: file SAR in <30 min |
| **5 ORIC** | Activities + evidence + verification + KPIs + extracts | Verified data feeding SAR |
| **6 Laboratory** | Full lab suite (port from prior build) | Optional sellable module |
| **7 Analytics** | Dashboards, 10–15 reports, dossiers | Management visibility |
| **8 ERP** | ERPNext co-install + Employee sync | HR/payroll/accounts live |
| **9 Product Packaging** | Multi-site, installer, per-client config templates, white-label | Sell to university #2 cheaply |
| **10 Harden & Launch** | Security audit, backups/DR, load test, pilot dept, docs, training | Go-live |

## 9. What I (Devin) Will Handle — concretely

| Workstream | Me | Needs you |
|---|---|---|
| All code, schema, workflows, portals, reports, fixtures | ✅ | — |
| Port reusable modules from `uaf_suite` (our code) | ✅ | — |
| Encode SAR-2026 proforma as live template | ✅ | Provide 2nd proforma (Arts/Hum/SS) |
| Docker dev + prod compose, deployment scripts | ✅ | Server/hosting choice |
| ERPNext install + integration mapping | ✅ | — |
| Branding/theme shell | ✅ | Logo, product name final |
| Docs (README, workflows, API, ops, training) | ✅ | — |
| Real payment gateway (1-Link/PSID) | ✅ integration layer | Bank credentials/contracts |
| Master-DB integration | ✅ sync engine | Their API/credentials/schema |
| Pilot rollout, pricing, sales | advise | ✅ you |
| Second-language (Urdu) UI | later | decide if needed |

## 10. Risks

| Risk | Mitigation |
|---|---|
| Faculty adoption failure (the real killer — every such system dies here) | Prefill + wizard + autosave → target <30 min/yr filing; pilot with friendly dept first |
| Scope creep (ERP + SAR + ORIC + lab is huge) | Phased; sellable at Phase 4; lab & ERP optional modules |
| "Looks like Frappe" | Branded portal for all end users; Desk hidden |
| Per-university divergence | Config-driven everything; no code forks |
| One-dev risk | Docs + tests + clean architecture from day 1 |
| Data security (CNIC, salaries, pen pictures are sensitive) | Private files, field-level perms, 2FA, encrypted DB, audit chain |

## 11. Commercial Model
- One-time or annual **per-university** license (never per-seat — our edge)
- Implementation + data-migration fee; annual AMC/support (recurring)
- On-prem (their server) or we host — their choice
- White-label: university's own brand/name on the portal

## 12. Open Decisions for Owner
1. Final product name — "UNI-MASS" as brand? Suggest expansion: *University Management, Appraisal & Services Suite*
2. Stack confirm: Option A (Frappe+ERPNext) vs B (Django) — recommendation is A
3. Keep/port `uaf_suite` code vs truly zero-line rewrite (recommend port — it's our code)
4. First target: single university pilot vs multi-tenant SaaS build order
5. Urdu localization needed?
6. Which ERP modules matter for your first client (payroll? accounts? assets?)

## 13. Appendix A — Real artifacts analysed
- **SAR-2026 proforma** (UAF, science faculties): full category/weight/rules structure §4.7
- **UAF salary slip**: bio/employment fields §4.2 (P.No, CNIC, NTN, BPS, DoB, joining, retirement, service length, VPF/ECR, bank)
- **Prior build**: 80 DocTypes, 6-routing-chain workflow engine, claim onboarding, private evidence store, verification system, lab suite, 10 reports, 5 print formats, scheduled jobs — all portable.

*Reviewers: challenge §6 (stack), §8 (phase order), and any missing features — corrections welcome.*
