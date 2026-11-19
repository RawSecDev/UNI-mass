# UNI-MASS v2 — Custom-Built Plan (No Frappe / No ERPNext)

Supersedes the stack decision (§6) and phase order (§8) of `PRODUCT_BLUEPRINT.md`. Product vision, pillars, roles and SAR/ORIC/Lab feature intent from that file still stand.

Sources used for this plan:
- `PRODUCT_BLUEPRINT.md`
- `SAR 2026 - All Faculties except Arts and Humanities, Social Sciences` (UAF proforma, 6 Dec)
- `SalarySlip_36395_2026_10.pdf` (UAF salary slip, used only to derive profile fields)

---

## 0. Decision: dropping Frappe — is it good?

**Yes, with eyes open.** It is a good decision for a product you will sell, but it costs more build time than the Frappe path. The trade:

| You gain | You pay for |
|---|---|
| Full ownership; no framework/GPL constraints; white-label is trivial | You must build: auth, permissions, audit trail, workflow engine, file storage, reports, PDF, jobs, notifications, admin screens |
| UI is entirely yours (no "looks like Frappe") | Admin CRUD screens are hand-built (mitigated by a generic metadata-driven admin grid, see §6.4) |
| Simple per-client deployment (one Docker stack) | Multi-tenancy/backups/upgrades are yours |
| Data model shaped exactly for SAR | No free ERP |

**Scope consequence:** ERP (payroll, GL, assets, procurement) is **removed from v1**. It was only cheap because of ERPNext. Payroll data is imported/read-only (salary slip import) later. Sell the **Appraisal + ORIC + Evidence + Workflow** product first; Lab is add-on; ERP-lite is a later add-on.

**Honest warning:** The previous `uaf_suite` code is Frappe-specific. The *domain design* (entities, routing chains, scoring rules) is reusable; the code is not. Treat it as a spec, not a port.

---

## 1. Technology stack (CONFIRMED: custom, Django + React/Next — no Frappe)

Decision taken by owner: **fully custom build**. Backend in Python (Django) — fastest custom option because Django admin, auth, migrations and DRF cover the CRUD/permission plumbing this domain needs. Frontend in TypeScript (Next.js) — browsers require JS either way.

| Layer | Choice | Why |
|---|---|---|
| Backend | Django 6 + Django REST Framework | admin, auth, ORM, migrations, permissions free; DRF for the API-first contract |
| ORM / DB | Django ORM + PostgreSQL 16 (SQLite for zero-dep dev) | relational integrity, JSONField for form definitions/scoring rules |
| Admin | Django Admin (themed, restricted to admin roles) | free back-office for org/config data — replaces the metadata admin grid idea |
| Cache/queue | Redis + Celery | reminders, escalations, PDF jobs, emails, imports, hash verification |
| Frontend | Next.js (React, App Router) + TanStack Query + React Hook Form + Zod | portal + admin in one app |
| Design system | Ported `uaf_portal.css` tokens (`--uaf-*`, Geist fonts, dark + light `data-uaf-theme`) | **UI must look identical in feel to the uaf_suite portal** — same dark/light theme switch |
| File storage | Local/private media in dev → S3-compatible (MinIO) in prod — private only | authorization-checked streaming, no public URLs |
| PDF | WeasyPrint (server-side HTML→PDF) | official 7-page SAR proforma render |
| Auth | Argon2id (Django hasher), JWT access + rotating refresh (SimpleJWT, httpOnly cookies), TOTP 2FA + email OTP | |
| Email/SMS | Django mail (SMTP) + pluggable SMS provider interface | OTP and alerts |
| API docs | drf-spectacular (OpenAPI 3) | contract for portal + future integrations |
| Search | Postgres full-text (pg_trgm) | no Elasticsearch needed |
| Tests | pytest + pytest-django (unit/API), Playwright (E2E) | scoring engine proven by fixtures |
| Deploy | Docker Compose (api, web, worker/celery, postgres, redis, minio, nginx); one stack per university (single-tenant per deployment) | simplest to sell/host/isolate |
| CI | GitHub Actions: lint (ruff, eslint), typecheck (mypy, tsc), test, build, image | |

**Tenancy choice:** one deployment + one database per university (not shared multi-tenant). Safer for sensitive data (CNIC, pen pictures), easier on-prem sale. A `tenant_setting` table holds name, logo, colors, cycle rules.

---

## 2. Architecture principles

1. **Everything configurable is data, not code**: forms, SAR templates, scoring rules, routing chains, grade bands, deadlines.
2. **Scoring engine is a pure function** `score(template, values, context) -> breakdown`, unit-tested against the real SAR proforma.
3. **Single source of truth**: activities (publications, grants, supervision…) are recorded once, verified once, referenced by SAR rows. SAR never copies data without a link.
4. **Claimed vs verified** are separate columns everywhere.
5. **Immutable history**: submitted SARs, stage actions and snapshots are append-only; changes create versions.
6. **Audit everything**: hash-chained audit log for state changes and sensitive reads.
7. **Authorization is server-side**: RBAC + scope (own / department / faculty / campus / all) + workflow-stage-based access.
8. **API-first**: UI uses the same REST API that is documented via OpenAPI.

---

## 3. Users, roles, scope

Roles are data; permissions are `resource:action` strings; each role assignment has a **scope** (`SELF | DEPARTMENT | FACULTY | CAMPUS | UNIVERSITY`).

| Role | Key permissions |
|---|---|
| FACULTY / STAFF | own profile, activities, evidence, SAR draft/submit, view own history |
| HOD (Chairman/Director) | dept SAR inbox, verify A (marks course file/OBE items), pen picture G1, endorse, return |
| PRINCIPAL | constituent college/sub-campus G1 portion (3 marks) |
| DEAN | faculty SAR inbox, verified scores, G2, forward, disqualification flag |
| ORIC_OFFICER | verification queue for research/innovation activity categories |
| VICE_CHANCELLOR | final inbox, G3, G for Professors (out of 10), lock SAR |
| REGISTRAR_HR | employee master, provisioning, claim approvals, monitoring |
| SYSTEM_ADMIN | org structure, templates, routing, cycles, users, settings |
| AUDITOR | read-only everything + audit log |
| GRIEVANCE_COMMITTEE | view SAR + complaints, record outcome (SAR proforma mentions this) |
| FINANCE / LAB roles / LAB_CLIENT | lab add-on phase only |

Authority roles come from **Authority Assignments** (person ↔ post ↔ org unit ↔ date range) so the HoD changes without changing routing. Officiating/delegation supported (§7.6).

---

## 4. Module A — Identity & onboarding

- Master Employee records loaded by Registrar/HR (CSV/XLSX import with validation + dry run + error report).
- **Claim-based signup**: user enters P.No + CNIC (+ official email) → system matches the master record → OTP to registered email/cell → set password → account linked. Reject unmatched or already-claimed. Rate-limit and lockout; every attempt logged (`account_claim_request`).
- Admin can bulk-invite, deactivate/reactivate (reason logged), reset 2FA, force password reset.
- Login: password + optional/required TOTP; session list and revoke; password policy; brute-force protection; CAPTCHA after N failures.
- Master sync stub: scheduled import from university HR source (CSV drop / REST) → diff log (`master_sync_log`); changes to designation/department create a **profile change request**, not silent overwrite.

---

## 5. Module B — Employee profile (derived from the salary slip + SAR header)

### 5.1 Core fields (from salary slip and SAR header)

| Field | Source | Notes |
|---|---|---|
| P.No (employee number) | slip | unique, immutable after claim |
| Full name | slip | |
| Designation | slip, SAR | Lecturer / Assistant Professor / Associate Professor / Professor / other staff designations (lookup) |
| Appointment type | SAR | `BPS_REGULAR`, `BPS_PROBATION`, `TENURED`, `TTS` |
| BPS grade | slip ("B.P.S.") | integer 1–22 |
| Department / Institute / Centre / Sub-Campus | slip, SAR | link to org unit |
| Faculty | SAR | derived from org unit, overridable |
| Date of birth | slip | |
| Date of joining service | slip | |
| Retirement / contract expiry date | slip | auto-computed (DoB+60) but editable for contract staff |
| Length of service (years, months) | slip | **computed**, never typed |
| Year on TTS/BPS in current designation | SAR header | computed from `designation_history` |
| CNIC | slip | validated format `#####-#######-#`; encrypted at rest |
| NTN | slip | |
| VPF No. / ECR No. | slip | ⚠ numeric mapping on the PDF text is ambiguous; confirm against the visual slip before finalizing |
| Official email, personal email, cell | SAR header | |
| Bank name, branch, account number | slip (NBP – University Branch) | encrypted; visible only to HR + self |
| Photo | optional | |

### 5.2 Child tables
- **Qualifications** (degree, field, institute, country, year, grade/CGPA, HEC attestation, evidence)
- **Experience** (organization, post, from/to, type)
- **Designation history** (designation, appointment type, BPS/TTS, from/to) — drives "year on TTS/BPS" and proportionate marking in 1st/2nd year
- **Trainings**
- **Additional charges / authority assignments** (Chairman, Dean, Hall Warden, Tutor, committee posts, with start/end) — feeds SAR Category F
- **Professional memberships, languages** (optional)

### 5.3 Rules
- Fields are tagged `source` (master / self / hr-verified) + `verified_by/at`. Master-owned fields (P.No, CNIC, DoB, DoJ, bank) are read-only to the employee; edits go through a **change request** approved by HR.
- **Profile completion wizard**: Bio → Qualifications → Experience → Contact → Bank → Review, with progress %. SAR submission is blocked until required sections are complete.
- Field-level read permissions: CNIC/NTN/bank masked unless the viewer has `profile:read_sensitive`.

### 5.4 Salary slip handling (optional, later)
The slip also contains pay components (e.g., substantive pay, allowances, deductions with codes). **Not stored in profile in v1.** Phase-later: payslip import (PDF/CSV) as read-only monthly records for self-view. Never put real people's data in seeds/tests — use fabricated fixtures only.

---

## 6. Module C — Core platform services

### 6.1 Organization model
`campus → faculty → department/institute/centre` (tree with type, code, head post). Constituent colleges / sub-campuses flagged `is_constituent` (changes G1 split).

### 6.2 Evidence repository
- Upload → virus-scan hook → SHA-256 → store in private bucket → `evidence_file` + `evidence_version`.
- Linked to any record via `evidence_link(entity_type, entity_id, file_id, label)`.
- Download only via `/files/:id` after permission check (owner, workflow participants for that item, auditors).
- Types: PDF preferred, images allowed, size limit configurable, MIME sniffing.
- **Hash audit chain**: each file/version records `prev_hash`, so tampering is detectable. Immutable snapshot at final approval references file hashes.

### 6.3 Audit log
Append-only `audit_entry(id, ts, actor, action, entity, entity_id, before, after, ip, prev_hash, hash)`. Exposed to Auditor/Admin with filters. Periodic chain verification job.

### 6.4 Metadata-driven admin
Django Admin themed to the product + a registry-driven config UI for org units, designations, lookup tables, templates, cycles, announcements — declared, not hand-coded. Includes import/export CSV.

### 6.5 Notifications
In-app (bell + inbox) + email (+ SMS optional). Templates stored in DB with variables. Events: item arrived in my queue, submitted, acted, returned with reason, reminder, deadline lapsed, cycle opened/closed, announcement, verification result. User preferences per channel. Queue-based with retries.

### 6.6 Jobs (Celery + Redis)
Reminders (T-7/T-3/T-1 days), escalation checks, hash-chain verification, master sync, email dispatch, PDF generation, report exports, orphan file cleanup.

### 6.7 Settings & branding
Name, logo, colors, locale, deadlines, password policy, file limits. Stored per deployment. Urdu/RTL support: i18n scaffolding from day 1 (English first).

---

## 7. Module D — Workflow engine (the heart; custom)

### 7.1 Concepts
- **Workflow definition** (versioned): name, applies-to document type, list of **stages**, **transitions**.
- **Stage**: `key`, label, **assignee resolver**, allowed actions, required inputs (e.g., "marks for A", "pen picture"), SLA days, escalation target.
- **Assignee resolver** (strategy): `AUTHORITY_OF(org_unit_of_subject, post=HOD)`, `AUTHORITY_OF(faculty, post=DEAN)`, `ROLE(ORIC_OFFICER)`, `ROLE(VC)`, `ROLE(REGISTRAR)`, `FIXED_USER`, `SUBJECT_SUPERVISOR`. Resolved at arrival time and stored on the task.
- **Routing matrix**: rules selecting a workflow by `(faculty/campus, designation, appointment type, additional charge)`. Examples (config rows, not code):
  1. Faculty member → HoD → Dean → (ORIC verifies research parts in parallel) → VC (final/lock)
  2. If subject *is* HoD/Chairman/Director/Principal → "endorsed by immediate superior" (Dean replaces HoD)
  3. If subject is Associate Professor and HoD is also Associate Professor → Dean writes G1+G2
  4. Professors → pen picture by VC (marks out of 10 for total G)
  5. Constituent college/sub-campus → Chairperson (2) + Principal (3)
  6. Dean as subject → VC
- Parallel branches (ORIC verification) with a join condition.

### 7.2 Runtime
- `workflow_instance(subject_type, subject_id, definition_version, status)`
- `workflow_task(instance, stage, assignee, status, due_at, opened_at, acted_at)`
- `workflow_action(task, actor, action, comment, payload, hash, ts)` (append-only)
- Actions: `APPROVE/VERIFY`, `SCORE` (saves marks), `COMMENT`, `RETURN` (reason mandatory, to any previous stage), `FORWARD`, `REJECT`, `REOPEN` (reason + approver).

### 7.3 My Pending inbox
Per-user queue grouped by type/stage, count badges, aging colors (green/amber/red from SLA), search/filter, bulk-open next item, one-click action page showing the subject, prefilled data, evidence viewer and previous comments.

### 7.4 Deadlines
Cycle-level config (UAF example: Faculty ≤ 10 Jan → HoD ≤ 20 Jan → Dean ≤ 31 Jan). Late submission policy configurable (block / allow with flag / admin extension with logged reason).

### 7.5 Escalation & reminders
Overdue → notify assignee + next authority + admin; admin can reassign with recorded reason.

### 7.6 Delegation / officiating
`delegation(from_user, to_user, scope, from_date, to_date, reason)`; vacant post → officiating assignment. Tasks show "acting on behalf of". Subject cannot act on own item; conflict-of-interest rule (cannot approve where you are the subject or a co-claimant).

### 7.7 E-sign
Each action stamps: name, designation, timestamp, IP, document hash; optional re-enter password/OTP for final stages. The SAR PDF replaces the "signature/date" lines with these stamps.

---

## 8. Module E — Dynamic form engine & universal prefill

- **Template**: sections → parameters (`type`, weight, caps, visibility rules, data source, evidence required, verifier role). Versioned per cycle.
- Field types: number, count×weight, money (million Rs), select, authorship role, IF-band, text, date, file, table-rows (e.g., list of publications selected from activity records).
- **Data sources**: `PROFILE.field`, `ACTIVITY.type(filter)`, `COMPUTED(expr)`, `MANUAL`, `AUTHORITY_WRITTEN`.
- On open: prefill → mark `prefilled-verified` / `prefilled-unverified` / `needs input`; the user only completes gaps and attaches evidence.
- Autosave (debounced PATCH), optimistic concurrency (version number), section checklist, submit-lock, validation summary.
- Expression language: restricted JSON-logic style (safe, no `eval`), unit-tested.

---

## 9. Module F — SAR engine (flagship; encoded from the real UAF 2026 proforma)

Applies to: Faculties of Agriculture, Sciences, Veterinary Sciences, Animal Husbandry, Food Nutrition & Home Sciences, Health & Pharmaceutical Sciences, Engineering & Technology. Applicable from January 2026. A **second template** (Arts, Humanities, Social Sciences) will be added when the document is provided.

### 9.1 Header (all prefilled)
Reporting period (from–to), name, designation, appointment type (BPS Regular / BPS Probation / Tenured / TTS), department/institute/centre/sub-campus, faculty, year on TTS/BPS in current designation, email, cell.

### 9.2 Category totals (sum = 100)

| Cat | Name | Max | Marked by |
|---|---|---|---|
| A | Academics (A1 teaching 25 + A2 supervision 15) | 40 | HoD marks A (faculty leaves blank per form note) — but claimed A1.1 and A2 are data-driven; HoD verifies |
| B | Research & Consultancy | 15 (10 for Math & Stat) | claimed; Dean verifies; ORIC screens |
| C | Scaling-up of Technology/Patents | 7 | claimed; ORIC/relevant office verifies |
| D | Publications | 13 | claimed; Dean verifies |
| E | Outreach / capacity building | 5 (10 for Math & Stat) | claimed; Dean verifies |
| F | Services to university | 10 | claimed; assigning office verifies |
| G | Pen Picture | 10 | authorities only (faculty cannot enter) |
| | **Grand total** | **100** | |

Rule: **Math & Stat department** B max = 10 and E max = 10 (so total stays 100).

### 9.3 Category A — Academics
**A1 Teaching (max 25)**
1. `(credit hours taught / approved credit hours) × 18` — excludes special problem and seminar. Practical of 3 contact hours counts 1.5 credit hours (e.g., Faculty of Agri. Engineering & Technology). Contact hours claimable for practicals only if ≥2 teachers jointly conduct. Ratio capped at 1.0 (max 18).
2. Course File, LMS and OBE evaluation (max 5; HoD in consultation with departmental OBE committee; Directorate of Academics evaluation sent to HoD). Five criteria, 1 mark each:
   - study material of all courses (Spring & Winter) on LMS
   - course files complete per OBE format
   - midterm/final/quizzes/assignments cover whole course content and CLOs
   - contents improved via benchmarking with renowned university/HEI
   - activity-based learning practiced, evidence on LMS
3. Students' evaluation / QEC report (max 2).

**A2 Student supervision (max 15)** — `weight × number`
| # | Item | Role | Weight |
|---|---|---|---|
| 1 | PhD theses produced | Supervisor 4 · Co-supervisor 3 · Member 1 | |
| 2 | PhD ongoing (after comprehensive exam qualified) | Supervisor 2 · Co-supervisor 1 · Member 0.5 (max 3 marks for member) | |
| 3 | M.Phil / M.Sc(Hons) / MS final theses produced | Supervisor (no student article) 2 · Supervisor (student article in ISSN journal) 2.5 · Co-supervisor 1 · Member 0.5 (max 3) | |
| 4 | Seminar / special problem (max 2) | Supervisor 1 | |
| 5 | FYP / capstone (undergraduate) | Supervisor/advisor 1 (max 5; **max 10 if fewer than 4 MS/MSc/MPhil students under supervision**) | |

- Alternative formula: if fewer than 2 postgraduate students under supervision, or no MS/PhD program exists → weight = `(teachers in dept / BS students in class) × 15`.
- Rule: marks for an article claimed under A2.3 (student-published) **cannot be claimed again in D**. The engine enforces this by tagging publication records `claimed_in = A2`.
- Rule: **Proportionate weighting** in 1st and 2nd year SARs of Lecturer/Assistant Professor where teaching/supervision isn't available (based on designation history).

### 9.4 Category B — Research & consultancy (max 15; 10 Math & Stat)
| # | Item | Weight | Cap |
|---|---|---|---|
| 1 | Funding as PI (R&D component) | 1 mark / million Rs | |
| 2 | Funding as Co-PI | 0.25 / million Rs | max 5 |
| 3 | Competitive projects screened at ORIC and submitted to funder (PI only) | 0.5 / project | max 4 projects |
| 4 | UAF-approved consultancy/testing service funds (min 0.5 million) | 2 | |
| 5 | Academia–industry linkage, MoU/agreement based | 1 | |
| 6 | Awards (International) — govt bodies / multilateral (UN, CGIAR, ICARDA, IOFS, OIC…) | 5 / award | |
| 7 | Awards (National) — govt bodies (HEC Best Teacher, Pak Academy of Sciences, Presidential…) | 4 / award | max 4 marks |

Rules: grants include earned, ongoing and completed within the assessment year; overlapping marks cannot be claimed; development-project amount without research component not counted.

### 9.5 Category C — Technology / patents (max 7)
1. Faculty-led startup via BIC/NIC as lead/founder (min turnover 0.25M) — 3
2. As co-lead/co-founder (min turnover 0.25M) — 2
3. Supervised student-led startup — 2
4. Patent/Variety/Breed/Technology/Product/Trademark/whole-genome sequence **certified** by regulatory body — 7 (main filer/PI only)
5. Patent/Trademark **submitted**, ORIC-verified — 1 each, max 2 (main filer/PI only)
6. NCBI-registered strains/sequence/gene/line — 1 each, max 4
7. Policy brief/report verified by the Center for Agri. Policy, Law and Governance — 1 each, max 4

### 9.6 Category D — Publications (max 13)
| # | Item | First/2nd/corresponding | Co-author | Cap |
|---|---|---|---|---|
| 1 | IF ≥ 4 | 6 | 3 | |
| 2 | IF 2 to <4 | 4 | 2 | |
| 3 | IF < 2 | 2 | 1 | max 4 |
| 4 | No IF, HEC-recognized journal | 0.5 | 0.25 | max 3 |
| 5 | Popular/policy/editorial/commentary/brochure | 0.5 | 0.25 | max 2 |
| 6 | Abstracts | 0.25 each | | max 1 |
| 7 | Book/Manual (ISBN/ISSN/DOI) | 3 foreign publisher · 1.5 local | | max 3 |
| 8 | Book chapters/booklet (foreign/local, ISBN/ISSN/DOI) | 1 | | max 3 |

Note: the form text says "1st / 2nd / corresponding" for IF≥4 and "1st / corresponding" for others — encode as configurable per-row eligible positions. Dedupe by DOI/title; one paper = one row.

### 9.7 Category E — Outreach (max 5; 10 Math & Stat)
| Item | Weight | Cap |
|---|---|---|
| On-farm demonstration/farm advisory (full crop cycle, report essential) | 4 / activity | |
| ≥2-day conference/symposium/workshop/seminar as organizer/convener/focal person/patron/secretary | Intl 4 · Natl 2 | max 2 activities |
| ≥2-day event as committee member | Intl 2 · Natl 1 | max 2 activities |
| 1-day event as organizer etc. | Intl 2 · Natl 1 | max 2 activities |
| 1-day event as committee member | Intl 1 · Natl 0.5 | max 2 activities |
| Scientific activity with oral/poster, keynote, resource person in training | Foreign 2 · Local 1 | max 4 |
| Webinar organizer | 0.25 | max 2 |
| Trainings/expo/short courses/field day/farmer day approved by university | 1 / activity | max 2 |
| Organizing privately sponsored events | 2 / activity | max 2 |
| Journal/Magazine editor/associate/subject/topic/guest editor | 2 / activity | max 2 |
| Radio/TV talk | 1 / activity | max 2 |
| M.Phil/PhD thesis review (other universities), project reviews, journal peer review (evidence) | 1 / activity | max 1 |
| International linkages (MoU/LOI approved at UAF) / adjunct faculty | 1 / activity | max 1 |
| National/industry linkages (MoU/LOI approved at UAF) | 0.5 / activity | max 1 |

Definitions: *International event = 2 foreign speakers (1-day) / 3 foreign speakers (2-day). National event = at least 3 national speakers from outside UAF.* The engine validates speaker counts when provided.

### 9.8 Category F — University services (max 10)
| # | Item | Weight | Cap |
|---|---|---|---|
| 1 | Academic admin: Dean / assisting VC as Dean | 8 | |
| | Director Institutes / Chairperson / Directors ORIC, QEC, Academics / Principals of constituent & community colleges | 6 | |
| | In-charge Institute or Department, Additional Director | 4 | |
| 2 | Non-academic admin assigned by statutory bodies/competent authority, **min 7 months** | | max 8 |
| | Principal officers, Chief Hall Warden/Hall Warden, DSA, Senior Tutor, Director | 6 | |
| | Deputy/Associate Hall Wardens, Additional Director, Chairs Ethics/Unfair Means Committees, Associate DSA, Associate Tutor, Station head (radio) | 4 | |
| | In-charge society/club, Tutor, Hostel Superintendent | 3 | |
| | Co-advisors/Co-tutors/Assistant Superintendent | 2 | |
| 3 | Assignment by Dean/Director/Chairman, ≥ 8 months semester basis (Area/Farm In-charge, Synopsis Scrutiny Convener, Permanent Store In-charge, Secretary BOS, Secretary Faculty Board, Coordinator Exams, Convener/Member OBE Committee…) | 2 / assignment | max 4 |
| 4 | Other short-term assignments notified by competent authority | 1 / assignment | max 4 |

Verification: by the department/institute/office that assigned the responsibility. Prefill from `authority_assignment` records with duration check (7/8 months).

### 9.9 Category G — Pen picture (max 10)
Parameters: Professionalism, Integrity, Leadership, Discipline, Teamwork, Workplace Ethics and Conduct. Each stage = free-text comment + marks.
- **G1 – HoD (max 5)**: Chairperson 2 + Principal 3 for constituent college/sub-campus; otherwise HoD marks up to 5.
- **G2 – Dean (max 3)**
- **G3 – Vice-Chancellor (max 2)**
- Pen picture of Lecturer/Asst Prof/Assoc Prof by HoD; if HoD is also Assoc Prof then Dean writes G1+G2. **Professors**: VC writes pen picture and assigns total G out of 10.
- Grading: Outstanding 9–10 · Excellent 7–8 · Good 5–6 · Satisfactory with remarks 4 · Unsatisfactory/Warning 1–3.
- **Minimum "Good" (G ≥ 5) is mandatory for the award of increment.**
- Pen pictures are confidential: visible only to the writing authority and higher authorities in the chain, never to the subject (config flag).

### 9.10 Outcome rules
- Overall assessment bands (percent):
  - Lecturer/Assistant Prof: Unsatisfactory ≤40 · Fair 41–49 · Satisfactory 50–69 · Good 70–79 · Excellent 80–89 · Outstanding ≥90
  - Associate Prof/Professor: Fair 41–59 · Satisfactory 60–69 · Excellent 80–94 · Outstanding ≥95 (Unsatisfactory and Good cells are blank/merged in the extracted text; **assumed ≤40 and 70–79 — confirm against the original proforma**)
  - Stored as `grade_band` rows, not hard-coded.
- **Increment thresholds** (minimum Grand Total for one annual increment):
  - BPS: Lecturer 50 · Asst Prof 55 · Assoc Prof 60 · Professor 65
  - TTS: Asst Prof 60 (1st and 2nd year only) · Asst Prof 70 · Assoc Prof 75 · Professor 80
- **Letter of appreciation**: BPS ≥ 80, TTS ≥ 85.
- **One additional increment**: BPS ≥ 90, TTS ≥ 95.
- Increment requires G ≥ "Good". Output flag `increment_eligible`, `appreciation`, `extra_increment`.
- **Wrong information/claims → disqualification** flag (Dean/VC, reason mandatory) with advisory note; recorded permanently.
- **Performance track**: total marks of last 5 years pulled from past locked SARs (or legacy import).
- Complaints → **SAR Grievance Committee** record (`sar_grievance`) linked to SAR.

### 9.11 Process & states
`DRAFT → SUBMITTED_BY_FACULTY (≤10 Jan) → HOD_REVIEW (≤20 Jan) → DEAN_VERIFICATION (≤31 Jan) → [ORIC parallel verification of B/C/D/E items] → VC_REVIEW → LOCKED`
- Side states: `RETURNED`, `REOPENED` (reason + approval → new version), `DISQUALIFIED`.
- The paper form requires a signed "7-pager" at HoD level; the digital replacement is the e-sign stamp plus PDF dossier download.
- Locked SAR → immutable `sar_snapshot` (JSON of values, scores, files hashes, stage actions, template version).

### 9.12 Prefill map
- B ← grants/projects/consultancy/awards/linkages (ORIC-verified only)
- C ← patents/startups/technology/NCBI/policy briefs (verified)
- D ← publications (DOI dedup; author position derived from author list)
- E ← outreach activities
- F ← authority assignments
- A2 ← supervision records
- A1 ← teaching load (manual claim + HoD verify; LMS/timetable sync later)
- G ← authority-written only
- Header ← profile

### 9.13 Deliverable: official PDF
HTML template reproducing the 7-page proforma layout (header, marks tables A–G, Dean verified scores, overall assessment tick, 5-year track, detailed category pages, pen picture + endorsements with e-sign stamps). Generated server-side, hashed, stored.

### 9.14 Testing the scoring engine
A fixture suite with hand-computed SARs (fabricated people) checking every cap, the Math & Stat variant, proportionate-year rule, constituent-college G split, TTS vs BPS thresholds, disqualification and double-claim prevention.

---

## 10. Module G — ORIC (year-round activity capture)

Entities with evidence + verification status (`DRAFT → CLAIMED → VERIFIED | REJECTED(reason)`); only VERIFIED feeds SAR/KPIs:
Publication(+authors), Research Grant(+investigators, financials per year), Research Project, Patent(+inventors), Technology, Startup(+founders), Industry Linkage, Award, Supervision, Training Activity, Consultancy Agreement, Invention Disclosure, Outreach Activity, Non-Teaching Staff record.

- **Verification office map**: category → verifying role/office (config).
- KPI dashboards (faculty/department/university), HEC/PHEC/THE/QS extract builders, annexure exports (CSV/XLSX/PDF).
- Announcements and funding opportunities → in-app + email.
- Academic information aggregates (programs, admissions, enrollments, graduates, accessibility) — reporting-level only, not a student system.

---

## 11. Module H — Laboratory (optional add-on, after v1)
Facilities/instruments (+bulk upload), test catalog and slot booking, client portal (public signup → email verify), sample lifecycle, invoices, pluggable payment gateway (1-Link/PSID/bank) with callback log, test reports with public verification page, breakdown tickets, preventive maintenance, vendors, training courses + certificates, revenue/utilization/TAT reports.

## 12. Module I — ERP-lite (later add-on)
Not built in v1. Candidates by client demand: leave/attendance, payslip import/view, asset register, procurement approvals (reusing the workflow engine). Alternative: expose the REST API/webhooks for integration with the client's existing ERP.

---

## 13. Data model (PostgreSQL, key tables)

**Platform:** `tenant_setting`, `user`, `credential`, `session`, `role`, `permission`, `role_permission`, `user_role(scope)`, `account_claim_request`, `provisioning_log`, `audit_entry`, `notification`, `notification_pref`, `email_template`, `job_log`.
**Org/People:** `campus`, `faculty`, `org_unit`, `post`, `authority_assignment`, `delegation`, `employee`, `designation`, `designation_history`, `qualification`, `experience`, `training`, `profile_change_request`, `master_sync_log`, `import_batch`.
**Evidence:** `evidence_file`, `evidence_version`, `evidence_link`.
**Workflow:** `workflow_definition`, `workflow_stage`, `routing_rule`, `workflow_instance`, `workflow_task`, `workflow_action`.
**Forms/SAR:** `evaluation_cycle`, `cycle_deadline`, `form_template`, `form_section`, `form_parameter`, `score_rule`, `grade_band`, `increment_rule`, `sar`, `sar_value`, `sar_score`, `pen_picture`, `sar_snapshot`, `reopen_request`, `sar_grievance`, `disqualification`.
**ORIC:** `publication`, `publication_author`, `grant`, `grant_investigator`, `project`, `patent`, `patent_inventor`, `technology`, `startup`, `startup_founder`, `industry_linkage`, `award`, `supervision`, `outreach_activity`, `consultancy`, `invention_disclosure`, `non_teaching_staff`, `verification_request`, `verification_office_map`, `announcement`, `funding_opportunity`, `academic_program`, `aggregate_*`.
**Lab (later):** as listed in blueprint §5.

Conventions: UUID PKs, `created_at/updated_at/created_by`, soft delete only where legally allowed, money as `numeric(14,2)`, all dates tz-aware, sensitive columns encrypted (CNIC, bank, NTN).

---

## 14. Phased delivery plan

Each phase ends with working, demoable, tested software.

| Phase | Scope | Exit criteria |
|---|---|---|
| **0 Foundation** | Monorepo, Docker dev stack, CI, auth skeleton, i18n, design system, settings/branding, audit log | `docker compose up` gives login page + health API; CI green |
| **1 Identity & People** | Org model, employee master import, claim signup + OTP, RBAC with scopes, 2FA, profile + wizard, change requests, authority assignments | A seeded user can claim account, complete profile, HR can verify |
| **2 Evidence + Form engine + Prefill** | Evidence repo (hash chain), form template engine, expression rules, prefill, autosave | A test form built from config prefills and saves with evidence |
| **3 Workflow engine + Inbox** | Definitions, routing matrix, tasks, My Pending, return/forward, delegation, SLAs, escalation, notifications, e-sign | Generic doc travels Faculty→HoD→Dean→VC with all actions |
| **4 SAR 2026** | Cycle mgmt, SAR template seed (§9), scoring engine + tests, pen picture, grading/increment, snapshot, PDF, performance track, disqualification, reopen, grievance | **Flagship**: faculty files SAR in <30 min; chain completes; official PDF matches proforma |
| **5 ORIC** | Activity modules + verification + KPI dashboards + extracts | Verified activities flow into SAR automatically |
| **6 Analytics/reports** | Role dashboards, 10–15 reports, CSV/XLSX/PDF | Management dashboards live |
| **7 Hardening & pilot** | Security review, backup/restore drill, load test, accessibility, docs, training, pilot with one department | Go-live signoff |
| **8 Packaging** | Installer, per-client config templates, white-label, upgrade scripts, demo dataset | University #2 deployable in a day |
| **9 Add-ons** | Lab, then ERP-lite by demand | Sellable modules |

**Sellable milestone: end of Phase 4/5.**

---

## 15. Security & compliance
OWASP ASVS L2 target; Argon2id; CSRF protection; strict CSP; rate limiting; field encryption (AES-256-GCM, keys from env/KMS); TLS only; private files only; least privilege DB user; audit chain verification; daily encrypted backups + tested restore; PII access logging; data retention config; secrets never in repo; fabricated seed data only (the sample salary slip belongs to a real person — do not commit it to a public repo).

## 16. UX
Branded portal, responsive/PWA-ready, accessible (WCAG AA). **Visual identity carries over from the uaf_suite portal**: same Geist typography, `--uaf-*` token scales (gray/accent/green/amber/red), dark theme default with light variant, theme switch in the topbar, same component language (topbar, hero+eyebrow, KPI cards, panels, tables, status pills). Product name/branding configurable per deployment. Key screens: login/claim, dashboard, profile wizard, activity lists, SAR workspace (section stepper, live score meter, validation, evidence side-panel), My Pending, action page (score/verify/return), cycle admin, template builder, routing editor, audit viewer, reports.

## 17. Risks
| Risk | Mitigation |
|---|---|
| Adoption (faculty won't use it) | prefill + wizard + autosave + pilot with friendly department |
| Scope creep | ERP and Lab excluded from v1; phases gated |
| Ambiguous proforma cells (grade band merged cells, VPF/ECR mapping) | all rules in config; confirm with university before go-live |
| University-specific divergence | config-driven; no forks |
| One-developer risk | tests, docs, clean modules from day 1 |
| Previous rejection | find the reason (see §18 Q1) and design to answer it |

## 18. Open questions (please answer — they change the design)
1. **Why was the project rejected** (price, features, vendor, technology, trust)? Everything should answer that.
2. ~~Stack confirm~~ — **RESOLVED: Django + DRF + PostgreSQL backend, React/Next.js frontend, fully custom (no Frappe).**
3. Second proforma (Arts, Humanities, Social Sciences) — provide to encode template #2.
4. Please verify the merged cells in the overall-assessment table and the VPF/ECR numbers on the salary slip (I assumed values flagged ⚠).
5. Product name/logo final? Urdu UI needed in v1?
6. Pilot target: UAF-specific first, or generic template-first for multiple universities?
7. Hosting: on-prem per university, or you host?
8. Is the previous `uaf_suite` repo available locally to mine as a spec?

---

## 19. Immediate next steps (once approved)
1. Create the monorepo + Docker stack + CI (Phase 0).
2. Set up Prisma schema for Platform/Org/People and seed fabricated data.
3. Implement auth + claim flow.
4. Write the scoring-engine tests from §9 **before** the UI, so SAR correctness is locked first.
