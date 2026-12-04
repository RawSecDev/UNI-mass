# Multi-Reports Data Pool Blueprint — UNI-MASS

> **Purpose:** UNI-MASS is a **multi-tenant SaaS faculty datapool**. Universities
> subscribe; their staff log in, contribute data once, and build a verified
> institutional datapool. Reports are generated outputs over that pool — SAR-2026
> first; HEC HES, HEC program reviews, TTS dossiers, QEC self-assessment,
> PEC/PREE accreditation, PHEC, faculty CVs after.
>
> **Product positioning decision (Dec 2026):** the app's visible identity is the
> datapool itself — data entry + verification. The SAR proforma report page is
> NOT shown to faculty; report generation is a downstream output product.
>
> Compiled: December 2026 — from the official SAR-2026 proforma, HEC/QEC/PEC/TTS
> published requirements, international CRIS/RIM platforms (Pure, Symplectic
> Elements, Converis, Interfolio, Watermark), India's national IRINS/VIDWAN
> system, and the CERIF/CASRAI interoperability standards.

---

## Part I — Research findings

### 1.1 The worldwide benchmark: CRIS/RIM systems

The product vision — staff log in, contribute data, institution keeps a verified
datapool, reports are generated from it — already exists as a mature product
category: **CRIS/RIM platforms** (Current Research Information Systems /
Research Information Management). Top universities worldwide run them:

| Platform | Vendor | Strength |
|---|---|---|
| **Pure** | Elsevier/RELX | CERIF-based relational model linking people, orgs, outputs, projects, awards |
| **Symplectic Elements** | Digital Science | automated harvest-and-claim engine for researcher outputs |
| **Converis** | Clarivate | built on Web of Science/InCites data |
| **Interfolio / Watermark** | — | faculty activity reporting + review workflow (US market) |

Their proven architecture is a three-layer pattern:

```
LAYER 1 — SOURCES:   faculty input + auto-harvest from authoritative systems
                     (ORCID, Crossref/DOI, Scopus, Web of Science, HR files)
LAYER 2 — THE POOL:  entity-relationship core — Person, OrgUnit, Project,
                     Publication, Grant, Patent, Event — with time-bounded
                     role links (international standard: CERIF/CASRAI)
LAYER 3 — REPORTS:   annual review, accreditation, CV, national statistics —
                     every report is a query over the pool
```

### 1.2 The single biggest lesson: do NOT ask faculty to type what machines can fetch

Pure/Symplectic **auto-harvest publications** from Crossref/Scopus/PubMed/ORCID
by matching author identifiers — the faculty member sees "is this yours?"
suggestions and clicks claim/reject. A 12-country CRIS data-quality study
(MDPI Publications 7(1):14) confirms manual typing is the #1 quality killer.

Auto-harvest + validate beats type-and-verify in every dimension:

- minutes instead of hours of faculty effort
- zero typos in citations
- fraud-proof by construction — you cannot claim a DOI whose public author
  list doesn't include you

**Implication for UNI-MASS:** DOI/ORCID harvesting is not a nice-to-have — it is
the core efficiency mechanism. Pakistani faculty publish mostly in indexed
journals with DOIs; one Crossref integration eliminates most typing in SAR
Category D permanently.

### 1.3 The identifiers spine — what makes multi-university possible

Global datapools join on persistent identifiers:

| Identifier | Entity | Role in UNI-MASS |
|---|---|---|
| **ORCID iD** | person | cross-institution join key — faculty moving universities carry their history |
| **DOI** | publication | auto-harvest + verification anchor |
| **ROR** | institution | university identity in exports |
| grant/award numbers | project | dedupe + cross-claim detection |
| ISSN / ISBN | journal / book | publication venue verification |

### 1.4 The national-scale precedent: India's IRINS/VIDWAN

India already built the national version of this vision — the closest analog
to the Pakistan context:

| Fact | Detail |
|---|---|
| **IRINS** (irins.org) | free SaaS research-information system for institutions, run by INFLIBNET (Ministry of Education, Govt. of India) — **2,195 institutions, 311,000 faculty profiles, 2.9M+ publications indexed** |
| **VIDWAN** (vidwan.inflibnet.ac.in) | national expert database layered on top — verified profiles, national researcher ID (Vidwan ID), ~20 lakh DOI-linked publications |
| Data ingestion | faculty edit profiles + **automated ingestion via ORCID, Scopus ID, ResearcherID, Google Scholar ID** + institutional Nodal Officers manage their university's people |
| Sustainability | annual audit — experts confirm/update yearly (exactly the SAR rhythm) |
| Validation | central team validates before activation; eligibility criteria enforced |
| Policy use | government and funding agencies consume the pool directly |

**Pakistan has nothing like this.** HEC collects annual Excel proformas by email
(HES proformas, focal-person trainings). Whoever builds the verified datapool
first becomes de facto national infrastructure — the real prize behind the
multi-university vision.

### 1.5 Interoperability standards worth aligning to

- **CERIF** (Common European Research Information Format, euroCRIS) — the
  canonical entity-relationship model for research information: base entities
  Person, OrgUnit, Project, Publication/output, Funding, Patent, Event, plus
  *link entities* carrying role+time semantics (a Person was PI on a Project
  from X to Y — affiliation is a time-bounded link, never a static attribute).
  CERIF 1.6.1 is deployed-stable; a 2.0 refactoring is underway.
- **CASRAI dictionary** — standard term definitions across CRIS products.
- **OpenAIRE Guidelines for CRIS Managers** (v1.2.0) — CERIF-XML exchange profile.
- **HEC Staff/Student Dropdown Codes** — Pakistan-specific canonical vocabularies
  for designations, degree titles, fields of study. Adopting these in dropdowns
  makes HEC template export zero-transform.

**Design consequence already validated:** UNI-MASS org/assignment models already
use time-bounded links (AuthorityAssignment start/end dates) — CERIF-style by
accident. Keep this pattern everywhere.

### 1.6 HEC/QEC/PEC published report requirements (Pakistan layer)

| Report | Source document | What it demands |
|---|---|---|
| HEC HES Faculty Detail (annual, mandatory for every HEI) | HEC HES Proformas 2023-24/2024-25 (hec.gov.pk/english/universities/hes) | per-faculty: designation, BPS/TTS, qualification detail, specialization, HEC attestation/equivalency, students supervised (PhD/MS), teaching load per semester (credit hrs) |
| HEC Program Review Template-A/B (PhD / MS-MPhil faculty) | HEC QA proformas (NUML/UOL QEC downloads) | per-program faculty: designation, permanent/visiting, degree title + specialization + university + year, post-qualification experience, current supervision counts, teaching load |
| TTS Model Statutes | HEC Model Tenure Track Process v2.0 | HEC-recognized publications only, PhD/MPhil produced + ongoing counts, postdoc (6-month continuous foreign or supervision equivalences), post-PhD experience years |
| HEC BPS eligibility criteria | HEC QA discipline-wise conditions | qualification divisions, post-PhD experience in HEC-recognized institutions (teaching/research vs professional counted differently), publication counts in last-5-years |
| QEC Self-Assessment Report (per program, 2-year cycle) | HEC Self-Assessment Manual | course files, CLO/PLO mapping + attainment, student evaluations, faculty qualifications, program-level aggregates |
| PEC accreditation course-file contents | PEC OBA Manual 2014 | exact course-file item list — samples of best/worst/average answer sheets, CLO taxonomy, PLO mapping, attainment records |
| PREE/IPES University Portfolio | HEC IPES 11-standards manual | dept-wise faculty by designation + employment type (full/part/contract/visiting/adjunct) with qualifications, student/faculty ratios, program enrollments |
| HEC Journals & Publications Policy 2024 | HEC R&I Division (amended 05-11-2025) | university QECs verify publications per HEC criteria; HEC journal categories W/X/Y |

### 1.7 Patterns from mature faculty-activity systems

| Pattern | Source | Lesson |
|---|---|---|
| Evidence-or-zero: "A Productivity Report without supporting documentation for a given area should receive a rating of Unsatisfactory" | WVU Digital Measures faculty procedures | evidence is not decoration — unsupported claims must not count |
| Activity data vs review data separation | Watermark Faculty Success / Workflow split | faculty claims and authority judgments are different channels — never mix |
| Auto-import from systems of record; faculty validates rather than types | Watermark migration guides; PMC5909879 | long-term: dept timetables, ORIC grant files, QEC scores are the true sources; short-term: those offices are the verifiers |
| Input vs Output separation — capture once, generate many reports | Princeton Interfolio | the pool is the asset; reports are queries |
| Proxy entry with clear audit trail | Watermark | records need visible verification provenance |
| ~15 universal activity domains | Watermark/Interfolio screens | reports are built from domains, not the reverse — mirrored in our 12-domain model |

---

## Part II — SAR-2026 fidelity gaps (proforma vs current implementation)

Line-by-line comparison of the official proforma against
`backend/apps/sar/template2026.py` + ORIC models. Severity: HIGH = wrong
marks/authority possible, MED = rule exists but unverifiable/unenforced.

| # | Proforma rule | Current state | Severity |
|---|---|---|---|
| 1 | A1 course-file/LMS/OBE marks (5) are **awarded by HoD** in consultation with dept OBE Committee; Directorate of Academics also sends input. Summary table notes "HOD to mark in A" | faculty self-types them as counts | HIGH — wrong authority model |
| 2 | PhD ongoing counts only **after student qualified comprehensive exam** | no comprehensive-date field on Supervision | HIGH — unverifiable |
| 3 | MS supervision 2.5-weight needs student article in ISSN journal; **same article cannot be re-claimed in D** | boolean flags exist; no link to actual publication record | MED — honor system |
| 4 | FYP alternate formula when no MS/PhD program exists: (teachers in dept / BS students in class) × 15 | only extended-cap variant implemented | MED — edge case |
| 5 | Proportionate weighting in A1+A2 for year-1/2 Lecturer/Asst Prof where teaching/supervision unavailable | not implemented | MED |
| 6 | International event = foreign speaker counts (>=3 for 2-day, >=2 for 1-day); national = >=3 outside-UAF speakers | `international` is a manual flag despite speaker-count fields existing | MED — derive it |
| 7 | Consultancy minimum 0.5 million to count | no validation | MED |
| 8 | "Overlapping marks cannot be claimed" (B); grants counted when earned/ongoing/completed in-year | `status_year` exists; no overlap prevention | MED |
| 9 | Patent certified by regulatory body; NCBI registration | no patent number, filing/grant dates, certifying body, or NCBI accession fields | HIGH — identifiers ARE the proof |
| 10 | Startup turnover >= 0.25M evidence | field exists; no evidence requirement | MED |
| 11 | Farm demos "report essential"; reviews "must have evidence"; trainings "university-approved" | `requires_evidence` on only 2 of 19 E params; no approval-reference field | MED |
| 12 | Header: "Year on TTS/BPS in current designation" | not captured on Employee | HIGH — TTS increment thresholds depend on it |
| 13 | Professors: VC writes all of G; if HoD is Assoc Prof, Dean writes G1+G2 for Assoc Profs | fixed HoD->Dean->VC chain | MED — delegation rules |
| 14 | F2 statutory assignments min 7 months; F3 dept assignments min 8 months | `months` field exists; scoring doesn't gate on it | MED |
| 15 | Books/book chapters require ISBN/ISSN/DOI | D5–D8 are typed counts — no records, no identifiers at all | HIGH — last flat-number hole in D |
| 16 | D5 popular articles, D6 abstracts — same flat-number problem | typed counts, no underlying records | HIGH |

**Already correct:** G>=5 mandatory for increment (engine `g_ok`), grade bands by
designation (2 cells flagged assumed), TTS appreciation/extra-increment
thresholds, Math&Stat B:10/E:10 variant hook, member caps, FYP extended cap,
5-year performance track, grievance table, disqualification field, ORIC
verification chain for ACTIVITY rows, editable-status gates on mutations.

### The flat-number problem (weakest points)

| Parameter | User types now | Should emerge from |
|---|---|---|
| `a1_teaching` (18 marks — biggest single weight) | one number | TeachingAssignment records, summed |
| `a1_approved_hours` | one number (the ratio denominator!) | program/semester context |
| `a1_lms/obe_file/clo/benchmark/activity_learning` (5) | five typed counts | CourseFile records, **HoD-awarded** |
| `a1_student_eval` (2) | typed number | QEC course feedback records |
| `d5/d6/d7/d8` | typed counts | Publication records with kind + ISBN |

### Critical architectural gap found

**Evidence files attach to SAR parameters — never to activity records.**
`EvidenceLink` is generic (content_type/object_id — built for exactly this) but
only wired to `SARValue`. The register form has zero file capability: a faculty
member adding a grant cannot attach the award letter to the grant. Records also
lack verification provenance (`verified_by`/`verified_at`/office).
`VerificationOfficeMap` routing exists and is enforced in `oric/views.py` but
all registers default to ORIC.

---

## Part III — The definitive data inventory (tiered by collection mode)

The key efficiency insight: **not all data costs the same effort**. Organize
collection by how each piece is obtained.

### TIER 1 — Auto-harvest / machine-collected (faculty just confirms)

| Data | Source mechanism | Faculty effort |
|---|---|---|
| journal publications with DOI (~most of category D) | Crossref lookup by DOI / ORCID sync — title, journal, authors, year, IF auto-fetched | click "mine/not mine" |
| NCBI sequences | accession number → NCBI verification | paste accession |
| ORCID profile sync (education/employment prefill) | ORCID OAuth connect once | one-time click |
| grants/awards processed through ORIC | ORIC office enters once; all claimants linked | confirm only |

### TIER 2 — Faculty types once, reused forever (profile layer)

| Domain | Fields (complete inventory) |
|---|---|
| **Identity** | name, father's name, CNIC, gender, DOB, domicile, nationality, marital status, photo, personal+official email, cell, postal address |
| **Service master** | P.No, designation + scale, appointment type (BPS regular/probation/tenured/TTS), department, faculty, campus, joining date, **date of entry into current designation**, confirmation date, tenure status, retirement/contract-expiry |
| **Promotion history** | rows: designation, scale, type, from–to — the whole career ladder |
| **Qualifications** | rows: degree title (HEC vocabulary), type (BS/MS/MPhil/PhD/PostDoc), specialization, university + HEC-recognized flag, country, start–end years, division/CGPA, distinction/medal, thesis title (MS/PhD), **HEC attestation/equivalency ref**, certificate scan |
| **Postdoctoral** | institution, country, duration months, field |
| **Experience history** | rows: organization, HEC-recognized flag, nature (teaching/research vs professional), post, scale, full/part-time, from–to, evidence letter |
| **Researcher identifiers** | ORCID iD, Google Scholar ID, Scopus ID, WoS ResearcherID — the auto-harvest keys |
| **Bank/payroll** (dormant, HR-owned) | already in model — reactivate when payroll reports arrive |

### TIER 3 — Per-activity entry (the SAR year, captured as things happen)

| Register | Fields per row | Rhythm |
|---|---|---|
| **Teaching** (new) | course code+title, program/level, section, semester+year, credit/contact/practical hrs, joint-teacher, enrollment, LMS link, timetable evidence | 2×/year per course |
| **Course files** (new) | CLOs+taxonomy+PLO map, assessment weights, grading policy, weekly plan, samples (best/worst/avg), CLO attainment, feedback score, CQI notes | 2×/year per course |
| **Supervision** | student reg-no+name, program, thesis title, role, committee, admission+comprehensive+defense dates, stage, linked student article, evidence | as it happens |
| **Grants** | number, title, agency+program, role, team, amount, start–end, status lifecycle, award letter | as it happens |
| **Patents/IP/startups** | registration numbers, dates, certifying body, country, turnover evidence, incubator refs, NCBI accessions | rare events |
| **Publications not auto-harvested** | non-IF/HEC-local/popular/books/chapters/conference: full citation + ISBN/ISSN + evidence | as published |
| **Outreach events** | title, organizing body, venue, dates, role, speaker counts, approval ref, evidence | as it happens |
| **Awards** | title, awarding body, level, date, notification evidence | rare events |
| **Admin services** | office-order number + issuer + dates — mostly auto-derived from HR appointments | rarely typed |
| **Professional service** (new) | editorships, reviewing, external thesis examining, society memberships | yearly top-up |
| **Faculty development** (new) | trainings/workshops attended + certificates | yearly top-up |

### Volume reality check

Per typical faculty per year: ~2–4 teaching rows, ~2–8 publications (mostly
auto-harvested), 0–3 grants, 0–2 supervision updates, a handful of outreach
rows. **Total manual effort with harvesting + evidence-at-entry: roughly 2–3
hours per year** — vs. the current 2–3 days of January panic. That efficiency
is what makes universities actually adopt, per the CRIS implementations
literature.

---

## Part IV — The 12-domain data pool schema plan

> Principle: data is collected once in activity domains; every report is a query.
> Fields marked NEW do not exist today; unmarked extend existing models.

### Domain 1 — Identity & service master (extend `people.Employee`)

| Field | Required by |
|---|---|
| gender, domicile, nationality, father's name, marital status, postal address | NEW — HEC HES faculty detail |
| **date of entry into current designation** | NEW — SAR header + TTS increment thresholds |
| `PromotionHistory` rows: designation, scale, appointment type (BPS/TTS), from–to | NEW — promotion dossiers, seniority |
| employment status per period: permanent / contract / visiting / adjunct / on-lien | NEW — HEC program review + PREE faculty tables |
| HEC degree attestation / equivalency ref + date | NEW — HES + Template-A/B column |
| confirmation date, tenure status | NEW — probation/tenure tracking |
| leave / service-break records | NEW — service-length corrections |
| (existing) p_no, name, cnic, designation, bps, dept, faculty, doj, contact | already present |

### Domain 2 — Qualifications (extend `people.Qualification`)

degree type normalized to HEC vocabulary · thesis title + specialization ·
awarding university + HEC-recognized flag + country · start/end years ·
division/CGPA · distinction/medal · HEC attestation/equivalency ref+date ·
post-doctoral experience (institution, foreign/local, continuous months — TTS
Assoc-Prof requirement) · certificate scan evidence.

### Domain 3 — Work history (extend `people.Experience`)

nature: teaching/research vs professional (HEC eligibility counts them
differently) · institution HEC-recognized flag · full-time/part-time · scale ·
experience-letter evidence.

### Domain 4 — Teaching (NEW — biggest gap + biggest payload)

**`TeachingAssignment`** — one row per course per semester:

| Field | Why |
|---|---|
| course code + title | cross-check vs dept timetable |
| program + level (BS/MS/PhD) + section | timetable cross-check |
| semester term (spring/fall) + year | SAR year filtering |
| credit hours / weekly contact hours / practical hours | credit-hour computation inputs |
| joint-teacher ref (practicals) | the 1.5-credit rule requires 2 joint teachers |
| enrollment count | workload evidence |
| LMS course link | clickable verification |
| evidence: timetable snapshot | proof |
| verification routing: **HoD** (not ORIC) | correct office |

**`CourseFile`** — one per teaching assignment; contents per PEC OBA manual /
QEC practice: course description (contents, textbooks, weekly lecture
breakdown, office hours) · CLOs with taxonomy levels mapped to PLOs ·
assessment tools + weightages, grading policy · sessional/midterm/final
schedule, question papers + model solutions · samples of best/worst/average
answer sheets (files) · makeup-class record · lab experiment breakdown · CLO
assessment + attainment results · instructor course feedback score (QEC input)
· corrective-action / CQI notes.

Consumers: SAR A1 (18+5+2 marks) · QEC self-assessment · PEC/NCEAC accreditation · HES teaching load.

### Domain 5 — Supervision (extend `oric.Supervision`)

student registration number · thesis title + degree program · admission/start
date · **comprehensive exam qualified date** (proforma gate) · defense date /
completion notification · stage progression (synopsis/comprehensive/writing/
defense) · **link to student's Publication record + ISSN** (enforces 2.5-weight
+ no-double-claim) · committee members · evidence: thesis cover + award
notification.

### Domain 6 — Publications (extend `oric.Publication`)

type: journal-IF / journal-non-IF / conference paper / popular / abstract /
book / book chapter (SAR ignores conference papers; CVs and TTS dossiers don't —
collect anyway) · ISSN, volume/issue/pages, publisher, month · **HEC category
W/X/Y**, quartile, indexing (WoS/Scopus) · impact factor + IF year · DOI +
CrossRef verification metadata · book/chapter: ISBN + publisher + foreign/local
(proforma mandate).

### Domain 7 — Grants & projects (extend `oric.ResearchGrant` / `Project`)

grant/agreement number + ORIC file reference · funding program · co-investigator
list · start/end dates + lifecycle (submitted/approved/ongoing/completed) ·
milestones/deliverables · linked outputs · award-letter evidence · enables
cross-claim duplicate detection (two PIs on one grant number = flag).

### Domain 8 — IP & commercialization (extend `Patent`/`Startup`/`Technology`)

patent application/registration number, filing+grant dates, certifying body,
country · variety/breed registration authority · **NCBI accession number**
(one-click external verification) · startup: BIC/NIC incubation reference,
turnover evidence required, linked supervised student · policy brief routing
to Center for Agri. Policy, Law & Governance.

### Domain 9 — Outreach & community (extend `oric.OutreachActivity`)

event title, organizing body, venue, exact dates · **approval reference —
notification/letter number + issuing authority** (proforma "approved by the
university") · speaker counts → **derive international/national** · role
evidence: invitation letter / certificate / photos.

### Domain 10 — Service to university & profession (split in two)

**University service** (extend `org.AdminAssignment`/`AuthorityAssignment`):
office order/notification number + issuing authority + issue date · duration
computed from start/end — enforce 7-month (F2) / 8-month (F3) gates in scoring ·
committee memberships (BoS secretary, faculty board, syndicate, statutory
bodies) with office orders.

**Professional service** (NEW register — absent from SAR but in every
CV/tenure dossier): journal editorships + reviewing · external thesis examining ·
conference organization outside UAF · professional society memberships (PEC,
learned societies) with membership numbers.

### Domain 11 — Faculty development (NEW register)

Trainings/workshops/certifications **attended**: title, organizer, days, year,
certificate evidence. Required in promotion dossiers and CVs.

### Domain 12 — Evidence & provenance as first-class infrastructure

`EvidenceLink` wired to **every activity record** (not just SAR parameters) ·
every record: `verified_by`, `verified_at`, verifying office — visible to
faculty · verification lifecycle DRAFT → CLAIMED → QUERIED → VERIFIED/REJECTED ·
evidence-requirement enforcement at SAR submit, per record.

---

## Part V — Consumer matrix: proof the pool covers the future

| Report | Domains consumed |
|---|---|
| SAR 2026 (live now) | 4, 5, 6, 7, 8, 9, 10-university + workflow G |
| HEC HES Faculty Detail (annual, mandatory) | 1, 2, 4 (teaching load per semester), 5 (supervision counts) |
| HEC Program Review Template-A/B | 1, 2 (HEC attestation), 3, 5 |
| TTS appointment/promotion dossier | 2 (postdoc), 3 (experience-type split), 5 (produced counts), 6 (HEC-recognized filter) |
| HEC BPS eligibility check | 2, 3, 6 (last-5-years publication counts) |
| QEC self-assessment report | 4 (course files + CLO/PLO chain), 1, 2 |
| PEC/NCEAC accreditation | 4 (full course-file contents), 1 |
| PREE/IPES university portfolio | 1 + aggregates of 4/5/6/7 |
| Faculty CV / web profile (free byproduct) | everything |

---

## Part VI — Multi-university SaaS transformation plan (CONFIRMED ARCHITECTURE)

### 6.1 The three-tier structure

```
TIER 1 — PLATFORM OWNER (the developer / super-admin)
  └─ own dashboard: sees ALL universities as clients
     manage subscriptions, activate/suspend tenants, monitor usage

TIER 2 — UNIVERSITY (tenant/client — one or multiple logins per uni)
  └─ university admin(s): manage their own staff, org structure,
     templates, verification offices — see ONLY their own data

TIER 3 — UNIVERSITY USERS (existing hierarchy, unchanged)
  └─ Faculty / HoD / Dean / VC / ORIC / Registrar — the roles and
     procedures already built; they enter data → datapool grows →
     verification chains run
```

### 6.2 UI shift: datapool-first, SAR report hidden

The SAR proforma page (`/sar`) is **hidden from the faculty-facing app** —
feature-flagged, NOT deleted. The app's visible identity becomes the datapool:
users build their verified record pool. SAR/HEC/QEC reports become generated
output products later (per Part V: reports are queries).

Faculty-visible surfaces after the shift: Dashboard (reframed around datapool
health — record counts, verification status, profile completeness instead of
SAR score focus), Events (entry), My Pending, Directory, Workspace, My Report,
Presence, Profile. HoD/Dean/VC SAR-review workflow pages go dormant with `/sar`.

**Rationale for feature-flag over deletion:** the SAR implementation is the
only complete end-to-end proof-of-value artifact and becomes the paid "SAR
report generator" output later. Zero cost to keep dormant, expensive to rebuild.

### 6.3 What survives the transformation

| Current piece | Fate |
|---|---|
| Events page + registers (data entry) | STAYS — becomes the core of the app |
| ORIC verification chain + offices | STAYS — verification is datapool quality control |
| Profile wizard + master records | STAYS — tier-2 profile data |
| Role hierarchy FACULTY→VC + workflow engine | STAYS as-is — per-tenant machinery |
| `/sar` report page + SAR workflow backend | DORMANT — feature-flagged, restorable |
| SAR scoring engine | DORMANT — same reasoning |
| DB-driven templates/workflows/org structure | PAYOFF — each tenant configures their own |

### 6.4 What needs building

**A. Tenancy core (the foundation — must go first)**

- `Tenant` model: university name, code, logo, subscription status/plan/expiry,
  created-at, active flag
- `tenant` FK on every data table (Employee, SAR, records, org units, workflow,
  evidence…) + **tenant-scoped query enforcement** — the critical security
  property: no query may ever cross tenants. Pattern: middleware resolves
  tenant from authenticated user → custom managers/querysets filter
  automatically. Audit risk if done casually: cross-university data leaks —
  needs careful implementation, not scattered per-view filtering.
- user membership: a user belongs to a tenant. v1 simplification:
  one-user-one-tenant (multi-university adjuncts get separate accounts per uni).

**B. Platform-owner dashboard (Tier 1 — new)**

- new role `PLATFORM_ADMIN` above everything (not tenant-scoped)
- universities list: status, staff counts, record counts, last activity
- actions: create university, activate/suspend, set plan/expiry, usage stats
- lives inside the same app at `/platform` — no separate codebase

**C. Tenant provisioning flow**

- platform owner creates university → system generates first university-admin
  login → admin configures org structure/faculties/departments → imports staff
  (`import_employees` CSV already exists) → staff claim accounts (`/claim` flow
  already exists)
- university multi-login = multiple REGISTRAR/ADMIN accounts within the tenant —
  already supported by the role model

**D. Frontend surgery**

- remove `/sar` from nav; dashboard reframed to datapool health; new `/platform`
  section for the owner

### 6.5 Product decisions (recommended defaults — confirm before build)

| # | Decision | Recommendation |
|---|---|---|
| 1 | SAR page: hide vs hard-delete | HIDE (feature-flag, restorable) |
| 2 | tenant onboarding: self-service signup vs owner-provisioned | owner-provisioned for v1 — simpler, safer, sales-driven |
| 3 | subscription enforcement: track-only vs blocking | track-only for v1 (status fields, no login blocking) |
| 4 | one user one university? | yes for v1 — simplest |
| 5 | existing demo data (fac1, hod, oric… + naveed) | becomes tenant #1 — permanent demo university for sales demos |

### 6.6 Requirements matrix — what the codebase already provides

| Requirement | Design answer | Status today |
|---|---|---|
| tenant isolation | university-scoped data partitioning — every row carries tenant | MISSING — single-tenant now |
| configurable org structure | faculties/departments/institutes/campuses differ per university | READY — org models support it |
| configurable SAR templates | proformas differ per university | READY — already DB-driven (`FormTemplate`/`FormParameter`) — biggest existing asset |
| configurable workflow chains | approval chains differ | READY — DB-driven (`WorkflowDefinition`) |
| configurable verification offices | who verifies what differs | READY — `VerificationOfficeMap` exists, needs real config |
| portable person identity | ORCID as cross-institution join key | MISSING — no ORCID field yet |
| standards-aligned entities | CERIF-style role+time links for clean export to any future national format | PARTIAL — assignments already time-bounded |
| per-tenant controlled vocabularies | HEC dropdown codes as baseline, overridable | MISSING |

### 6.7 Effort assessment

| Chunk | Weight |
|---|---|
| tenancy core + query enforcement + migration of existing data into tenant #1 | the heavy lift — touches every model and query |
| platform-owner dashboard + provisioning flow | medium — standard CRUD + roles |
| auth/membership changes | medium |
| frontend SAR removal + dashboard reframe | small |

**Ordering rationale:** tenancy pulled forward ahead of the deep-domain
expansion (Parts III–IV) — multi-tenancy is cheapest to build before new
models ship, because every new model then arrives tenant-native.

---

## Part VII — New app functions (scenario workflows)

| # | Function | What it enables |
|---|---|---|
| 1 | record-level evidence — files/URLs on every register row via existing generic `EvidenceLink` | proof sits on the record; parameter evidence secondary |
| 2 | verification provenance — verified_by/at/office stamped and visible per record | "who verified this, when" becomes a field |
| 3 | query loop — verifier's third option besides verify/reject: ask; faculty answers/attaches, resubmits; thread preserved | real offices ask before rejecting; cuts friction |
| 4 | **DOI auto-harvest + verification via Crossref** — suggest publications, faculty claims/rejects | the efficiency breakthrough; fake publications nearly impossible |
| 5 | **ORCID integration** — connect once, sync education/employment/works | prefill profile; portable identity |
| 6 | per-record evidence enforcement at submit | no proof → doesn't count (WVU rule) |
| 7 | cross-claim duplicate detection — same DOI / student reg-no / grant number claimed by two faculty → ORIC flag | catches fraud + honest PI/co-PI collisions |
| 8 | correct verifier routing — teaching/course files → HoD; research/patents → ORIC; consultancy → ORIC+treasurer; approvals → academics directorate | verification by the office that actually knows |
| 9 | declaration at submit — proforma's exact warning + hash-stamped attestation | legal weight at the moment of claiming |
| 10 | year-round capture nudges — dashboard prompts, semester-end reminders | kills January panic-typing |
| 11 | HoD course-file marking interface — the 5 A1 marks become authority-awarded during review | implements the proforma's actual instruction |
| 12 | controlled vocabularies from HEC Staff/Student Dropdown Codes | zero-transform export to HEC templates |

---

## Part VIII — Collection strategy: deep data without burying faculty

1. **Semester rhythm for teaching** — teaching + course-file capture twice a
   year per course; small repeated effort beats annual panic. Dashboard nudges
   at semester end.
2. **Office-sourced where the paper already exists** — ORIC holds grant files;
   departments hold timetables; QEC holds evaluation scores. Long-term: import
   channels. Short-term: those offices are the verifiers.
3. **Machine verification wherever possible** — DOI→Crossref, NCBI accession,
   ISBN lookup, ORCID sync. Each removes human verification load.
4. **Controlled vocabularies everywhere** — typing less, matching more.
5. **Progressive enforcement** — year 1: collect everything, verify SAR-critical
   fields; year 2+: tighten evidence requirements as the pool matures.
6. **Nodal-officer pattern** (from VIDWAN) — each department/faculty has a data
   steward who can assist/manage records for their unit, easing adoption for
   less technical faculty.

---

## Part IX — Build order (tenancy-first, per the confirmed SaaS pivot)

> Revised Dec 2026: multi-tenancy pulled to the front — cheapest before the
> deep-domain expansion, because every new model then ships tenant-native.
> The SaaS pivot also reframes phases: Phase A = become a SaaS datapool;
> Phase B = deepen the pool; Phase C = generate reports.

### Phase A — SaaS transformation

| Step | Work | Why |
|---|---|---|
| A1 | tenancy core: `Tenant` model, tenant FK everywhere, middleware + tenant-scoped managers, existing data migrated into tenant #1 (demo university) | the foundation — no query may ever cross tenants |
| A2 | `PLATFORM_ADMIN` role + owner dashboard at `/platform` — universities list, create/activate/suspend, usage stats | Tier-1 control surface |
| A3 | tenant provisioning flow — create uni → first admin login → org setup → staff import/claim | onboarding pipeline (mostly reuses existing import + claim) |
| A4 | frontend surgery: `/sar` hidden behind feature flag, dashboard reframed to datapool health, SAR review pages dormant | the datapool-first identity |

### Phase B — datapool deepening

| Step | Work | Why |
|---|---|---|
| B1 | record-level evidence + verification provenance | trust foundation; infrastructure already exists |
| B2 | TeachingAssignment register + auto-computed credit hours | biggest data hole + biggest future payload (HES/QEC) |
| B3 | Supervision depth fields + student-article linkage + comprehensive gate | proforma rules become enforceable |
| B4 | Publication types (conf/popular/abstract/book/chapter) + ISBN/ISSN + **Crossref DOI harvest/verify** | kills flat numbers; the efficiency breakthrough |
| B5 | ORCID integration — researcher identifiers + sync prefill | portable identity; harvest keys |
| B6 | query loop + correct office routing config | verification workflow quality |
| B7 | depth fields for grants/consultancy/awards, patents/NCBI/startups, outreach approvals | section completion |
| B8 | domain extensions: promotion history, professional service, faculty development, HEC vocabularies | pool completeness — the multi-report enabler |

### Phase C — report generation (the revenue products)

| Step | Work | Why |
|---|---|---|
| C1 | re-activate SAR proforma as a generated output (per-tenant feature flag) + proforma-fidelity fixes (authority-awarded A1, comprehensive gate enforcement, proportionate A, TTS year-in-designation, G delegation, F duration gates, international derivation) | first sellable report — the original use case, now correct |
| C2 | **HEC HES Faculty Detail export** | the multi-report thesis proof — one pool, second report |
| C3 | faculty CV / profile export | free byproduct, user-facing delight |
| C4 | QEC/TTS/PREE report generators | the long tail of institutional value |

**Sequencing logic:** A before B because new models must ship tenant-native;
B before C because reports are only as good as the pool depth; SAR reactivation
deliberately deferred into C — its fidelity fixes (Part II) are cheaper to
implement on top of deep domains than on the shallow ones.

---

## Part X — Sources

- SAR-2026 proforma: `SAR 2026- All Faculties except Arts and Humanities, Social Sciences - 6 December.docx` (repo root)
- HEC HES data collection: hec.gov.pk/english/universities/hes — HES Proformas + Faculty Detail 2023-24/2024-25 + Staff/Student Dropdown Codes
- HEC faculty eligibility: hec.gov.pk/english/services/universities/QA — discipline-wise conditions
- HEC Journals & Publications Policy 2024 (amended 05-11-2025)
- HEC Model Tenure Track Process v2.0; QAU Tenure Track Statutes v2.0
- HEC Self-Assessment Manual (QEC) — qec.uet.edu.pk mirror
- PEC OBA Manual 2014 + PEC SAR guidelines — pec.org.pk
- HEC IPES 11-standards manual (PREE/university portfolio)
- HEC program review proformas — NUML/UOL/MUST QEC template downloads
- WVU faculty evaluation procedures 2025-26 — faculty.wvu.edu
- Princeton Interfolio Academic Activity Reporting guide — interfolio.princeton.edu
- Watermark Faculty Success documentation — support.watermarkinsights.com
- Interfolio FAR activity definitions — fau.edu
- "Issues and Opportunities on Implementing an Online Faculty Review System" — PMC5909879
- "Quality Issues of CRIS Data: An Exploratory Investigation with Universities from Twelve Countries" — MDPI Publications 7(1):14, 2019
- CERIF data model + vocabularies — eurocris.org / cerif.eurocris.org; CASRAI dictionary — casrai.org
- OpenAIRE Guidelines for CRIS Managers v1.2.0
- IRINS — irins.org (INFLIBNET Centre, India); VIDWAN national expert database — vidwan.inflibnet.ac.in (+ policy & data manual)
- Tambellini Group: "The Blending of Research Information Management and Faculty Information Management"
- ACRL "Keeping Up With... Research Information Management Systems" — ala.org
