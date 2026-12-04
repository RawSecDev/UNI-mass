# Multi-Reports Data Pool Blueprint — UNI-MASS

> **Purpose:** Design the UNI-MASS database as a deep, verified faculty data pool.
> SAR-2026 is the first consumer. The same pool must feed future reports — HEC HES,
> HEC program reviews, TTS dossiers, QEC self-assessment, PEC/PREE accreditation,
> faculty CVs — without re-collecting data.
>
> Compiled: December 2026, from the official SAR-2026 proforma, HEC/QEC/PEC/TTS
> published requirements, and the data models of mature faculty-activity systems
> (Watermark Faculty Success, Interfolio FAR, Digital Measures).

---

## 1. Research findings — what the target reports actually demand

### 1.1 Key discovery: the target reports are already fully specified

These are not guesses — each is a published document with exact fields:

| Report | Source document | What it demands |
|---|---|---|
| HEC HES Faculty Detail (annual, mandatory for every HEI) | HEC HES Proformas 2023-24/2024-25 (hec.gov.pk/english/universities/hes) | Per-faculty: designation, BPS/TTS, qualification detail, specialization, HEC attestation/equivalency, students supervised (PhD/MS), teaching load per semester (credit hrs) |
| HEC Program Review Template-A/B (PhD / MS-MPhil faculty) | HEC Quality Assurance proformas (e.g. NUML/UOL QEC downloads) | Per-program faculty list: designation, permanent/visiting, degree title + specialization + awarding university + year, post-qualification experience, current supervision counts, teaching load |
| TTS Model Statutes (appointment/promotion) | HEC Model Tenure Track Process v2.0 | HEC-recognized publications only, PhD/MPhil produced + ongoing counts, postdoc (6-month continuous foreign, or supervision equivalences), post-PhD experience years |
| HEC faculty eligibility criteria (BPS appointments) | HEC QA eligibility conditions per discipline | Qualification divisions, post-PhD experience in HEC-recognized institutions (teaching/research vs professional counted differently), publication counts in last-5-years |
| QEC Self-Assessment Report (per program, 2-year cycle) | HEC Self-Assessment Manual (qec.uet.edu.pk mirror) | Course files, CLO/PLO mapping + attainment, student evaluations, faculty qualifications, program-level aggregates |
| PEC accreditation course-file contents (OBA manual) | PEC OBA Manual 2014 / SAR guidelines | Exact course-file item list (see §4 Domain 4) — "samples of best, worst and average answer sheets", CLO taxonomy levels, PLO mapping, attainment records |
| PREE / IPES University Portfolio (institutional accreditation) | HEC IPES 11-standards manual | Dept-wise faculty counts by designation + employment type (full/part/contract/visiting/adjunct) with qualifications, student/faculty ratios, program enrollments |
| HEC Journals & Publications Policy 2024 | HEC R&I Division policy (as amended 2025) | QECs verify publications per HEC criteria; HEC journal categories; validity/verification responsibility sits with university QEC |

**Critical vocabulary insight:** HEC publishes standardized **"Staff Dropdown Codes"** and
**"Student Dropdown Codes"** — canonical vocabularies for designations, degree titles,
fields of study. If UNI-MASS adopts these vocabularies in dropdowns *now*, the data pool
maps into HEC templates later with zero transformation.

### 1.2 Patterns from mature faculty-activity systems

| Pattern | Source | Lesson |
|---|---|---|
| Evidence-or-zero: "A Productivity Report without supporting documentation for a given area should receive a rating of Unsatisfactory" | WVU Digital Measures faculty procedures | Evidence is not decoration — unsupported claims must not count |
| Activity data vs review data separation: activity records live in the pool; reviewer-contributed marks live in workflow | Watermark Faculty Success / Workflow split | Faculty claims and authority judgments are different channels — never mix them |
| Auto-import from systems of record — courses taught come from registrar/SIS, grants from the sponsored-projects office; faculty *validates* rather than types | Watermark migration guides; university online-review research (PMC5909879) | Long-term: dept timetables, ORIC grant files, QEC scores are the true sources. Short-term: those offices are the *verifiers* |
| Input vs Output: capture validated data once, generate many reports (vita, annual review, tenure) | Princeton Interfolio guide | The pool is the asset; reports are queries |
| Proxy entry with clear audit trail of who changed what, when | Watermark proxy feature | Records need visible verification provenance |
| ~15 universal activity domains: teaching, directed student learning, publications, presentations, grants, consulting, awards, professional memberships, licensures/certifications, university service, professional service, faculty development, non-credit instruction, mentoring, workload | Watermark Faculty Accomplishment screens; Interfolio FAR definitions (FAU) | Reports are built from domains, not the reverse. Our 12-domain model below mirrors this |

---

## 2. SAR-2026 fidelity gaps (proforma vs current implementation)

Line-by-line comparison of the official proforma against `backend/apps/sar/template2026.py` + ORIC models. Severity: HIGH = wrong marks/authority possible, MED = rule exists but unverifiable/unenforced.

| # | Proforma rule | Current state | Severity |
|---|---|---|---|
| 1 | A1 course-file/LMS/OBE marks (5) are **awarded by HoD** in consultation with dept OBE Committee; Directorate of Academics also sends input. Summary table notes "HOD to mark in A" | Faculty self-types them as counts | HIGH — wrong authority model |
| 2 | PhD ongoing counts only **after student qualified comprehensive exam** | No comprehensive-date field on Supervision | HIGH — unverifiable |
| 3 | MS supervision 2.5-weight needs student article in ISSN journal; **same article cannot be re-claimed in D** | Boolean flags exist; no link to actual publication record | MED — honor system |
| 4 | FYP alternate formula when no MS/PhD program exists: (teachers in dept / BS students in class) × 15 | Only extended-cap variant implemented | MED — edge case |
| 5 | Proportionate weighting in A1+A2 for year-1/2 Lecturer/Asst Prof where teaching/supervision unavailable | Not implemented | MED |
| 6 | International event = foreign speaker counts (>=3 for 2-day, >=2 for 1-day); national = >=3 outside-UAF speakers | `international` is a manual flag despite speaker-count fields existing | MED — derive it |
| 7 | Consultancy minimum 0.5 million to count | No validation | MED |
| 8 | "Overlapping marks cannot be claimed" (B); grants counted when earned/ongoing/completed in-year | `status_year` exists; no overlap prevention | MED |
| 9 | Patent certified by regulatory body; NCBI registration | No patent number, filing/grant dates, certifying body, or NCBI accession fields | HIGH — identifiers ARE the proof |
| 10 | Startup turnover >= 0.25M evidence | Field exists; no evidence requirement | MED |
| 11 | Farm demos "report essential"; reviews "must have evidence"; trainings "university-approved" | `requires_evidence` on only 2 of 19 E params; no approval-reference field | MED |
| 12 | Header: "Year on TTS/BPS in current designation" | Not captured on Employee | HIGH — TTS increment thresholds depend on it |
| 13 | Professors: VC writes all of G; if HoD is Assoc Prof, Dean writes G1+G2 for Assoc Profs | Fixed HoD->Dean->VC chain | MED — delegation rules |
| 14 | F2 statutory assignments min 7 months; F3 dept assignments min 8 months | `months` field exists; scoring doesn't gate on it | MED |
| 15 | Books/book chapters require ISBN/ISSN/DOI | D5–D8 are typed counts — no records, no identifiers at all | HIGH — last flat-number hole in D |
| 16 | D5 popular articles, D6 abstracts — same flat-number problem | Typed counts, no underlying records | HIGH |

**Already correct:** G>=5 mandatory for increment (engine `g_ok`), grade bands by designation
(2 cells flagged assumed), TTS appreciation/extra-increment thresholds, Math&Stat
B:10/E:10 variant hook, member caps, FYP extended cap, 5-year performance track,
grievance table, disqualification field, ORIC verification chain for ACTIVITY rows,
editable-status gates on mutations.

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
`EvidenceLink` is generic (content_type/object_id — built for exactly this) but only
wired to `SARValue`. The register form has zero file capability: a faculty member adding
a grant cannot attach the award letter to the grant. Records also lack verification
provenance (`verified_by`/`verified_at`/office). `VerificationOfficeMap` routing exists
and is enforced in `oric/views.py` but all registers default to ORIC.

---

## 3. The 12-domain data pool

> Principle: data is collected once in activity domains; every report is a query.
> Fields marked NEW do not exist today; unmarked are extensions of existing models.

### Domain 1 — Identity & service master (extend `people.Employee`)

| Field | Notes / required by |
|---|---|
| gender, domicile, nationality | NEW — HEC HES faculty detail |
| **date of entry into current designation** | NEW — SAR header + TTS increment thresholds |
| `PromotionHistory` rows: designation, scale, appointment type (BPS/TTS), from–to | NEW — promotion dossiers, seniority, TTS tracking |
| employment status per period: permanent / contract / visiting / adjunct / on-lien | NEW — HEC program review + PREE faculty tables |
| HEC degree attestation / equivalency ref + date | NEW — HES + Template-A/B column |
| leave / service-break records | NEW — service-length corrections, probation |
| (existing) p_no, name, cnic, designation, bps, dept, faculty, doj, contact | already present |

### Domain 2 — Qualifications (extend `people.Qualification`)

| Field | Notes |
|---|---|
| degree type normalized to HEC vocabulary (BS/MS/MPhil/PhD/PostDoc) | controlled dropdown |
| thesis title + area of specialization | Template-A/B columns |
| awarding university + HEC-recognized flag + country | exists partially |
| start/end years, division/CGPA/grade, distinction/medal | NEW |
| HEC attestation/equivalency reference + date | NEW — mandatory column in HEC templates |
| post-doctoral experience: institution, foreign/local, continuous months | NEW — TTS Assoc-Prof requirement |
| degree certificate scan | evidence |

### Domain 3 — Work history (extend `people.Experience`)

| Field | Notes |
|---|---|
| nature: teaching/research vs professional | NEW — HEC eligibility counts them differently |
| institution HEC-recognized flag | NEW — same reason |
| full-time/part-time, scale | NEW |
| evidence (experience letter) | optional |

### Domain 4 — Teaching (NEW — biggest gap + biggest payload)

**`TeachingAssignment`** — one row per course per semester:

| Field | Why |
|---|---|
| course code + title | cross-check vs dept timetable |
| program + level (BS/MS/PhD) + section | timetable cross-check |
| semester term (spring/fall) + year | SAR year filtering |
| credit hours / weekly contact hours / practical hours | credit-hour computation inputs |
| joint-teacher ref (for practicals) | the 1.5-credit rule requires 2 joint teachers — currently uncheckable |
| enrollment count | workload evidence |
| LMS course link | clickable verification |
| evidence: timetable snapshot | proof |
| verification routing: **HoD** (not ORIC) | correct office |

**`CourseFile`** — one per teaching assignment; contents per PEC OBA manual / QEC practice:

- course description: contents, textbooks, weekly lecture breakdown, office hours
- **CLOs with taxonomy levels, mapped to PLOs** (OBE core)
- assessment tools + weightages, grading policy
- sessional/midterm/final schedule; question papers + model solutions
- **samples of best/worst/average answer sheets** (file uploads)
- makeup-class record; lab experiment breakdown + conduct record
- CLO assessment + attainment results
- **instructor course feedback score** (QEC input)
- corrective-action / CQI notes for next session

Consumers: SAR A1 (18 + 5 + 2 marks) · QEC self-assessment · PEC/NCEAC accreditation · HES teaching load.

### Domain 5 — Supervision (extend `oric.Supervision`)

| Field | Proforma rule it unlocks |
|---|---|
| student registration number | unique, verifiable, dedupe |
| thesis title + degree program name | evidence matching; MS/MPhil/PhD clarity |
| admission/start date | duration sanity |
| **comprehensive exam qualified date** | ongoing-PhD gate (proforma rule 2) |
| defense date / completion notification date | produced-in-year correctness |
| stage progression: synopsis / comprehensive / writing / defense | authenticity |
| **link to student's Publication record + ISSN** | the 2.5-weight rule + no-double-claim-in-D become enforceable |
| committee members | completeness |
| evidence: thesis cover + award notification | proof |

### Domain 6 — Publications (extend `oric.Publication`)

| Field | Notes |
|---|---|
| type: journal-IF / journal-non-IF / **conference paper** / popular / abstract / book / book chapter | SAR ignores conference papers; CVs and TTS dossiers don't — collect anyway |
| ISSN, volume/issue/pages, publisher, month | full citation for CV/vita generation |
| **HEC category (W/X/Y)**, quartile (Q1–Q4), indexing (WoS/Scopus) | HEC/TTS recognized-publication filtering |
| impact factor + **IF year** (which JCR edition) | verifiability |
| DOI + **CrossRef auto-verification metadata** | fake-publication killer |
| book/chapter: **ISBN + publisher + foreign/local** | proforma mandate for D7/D8 |

### Domain 7 — Grants & projects (extend `oric.ResearchGrant` / `Project`)

| Field | Notes |
|---|---|
| grant/agreement number + ORIC file reference | paper-trail join; cross-claim duplicate detection (two PIs on one grant = flag) |
| funding program (HEC NRPU, PSF, industry…) | structured agency data |
| start/end dates + lifecycle: submitted / approved / ongoing / completed | proforma counts earned+ongoing+completed; enables overlap rules |
| co-investigator list | cross-verification |
| milestones/deliverables, linked outputs | future impact reporting |
| evidence: award letter | the single most obvious proof |

### Domain 8 — IP & commercialization (extend `Patent`/`Startup`/`Technology`)

| Field | Notes |
|---|---|
| patent application/registration number, filing date, grant date, certifying body, country | externally checkable identifier |
| variety/breed/technology registration authority | same |
| **NCBI accession number** | verifiable at NCBI in one click — auto-link candidate |
| startup: BIC/NIC incubation reference, turnover evidence required, linked supervised student | proforma conditions |
| policy brief verification routing (Center for Agri. Policy, Law & Governance) | `VerificationOfficeMap` row |

### Domain 9 — Outreach & community (extend `oric.OutreachActivity`)

| Field | Notes |
|---|---|
| event title, organizing body, venue, exact dates | context |
| **approval reference — notification/letter number + issuing authority** | proforma "approved by the university" — currently no field |
| speaker counts → **derive international/national** (rule 6) | proforma definition |
| role evidence: invitation letter / certificate / photos | per-record proof |

### Domain 10 — Service to university & profession (split in two)

**University service** (extends `org.AdminAssignment`/`AuthorityAssignment`):
- **office order/notification number + issuing authority + issue date** — cite the paper that created the duty
- duration computed from start/end dates; enforce 7-month (F2) / 8-month (F3) gates in scoring
- committee memberships: BoS secretary, faculty board, syndicate, statutory bodies — with office orders

**Professional service** (NEW register — absent from SAR but in every CV/tenure dossier):
- journal editorships + reviewing service (journal, role, publisher, years)
- external thesis examining (university, level, year)
- conference organization outside UAF
- professional society memberships (PEC, learned societies) — membership number

### Domain 11 — Faculty development (NEW register)

Trainings/workshops/certifications **attended** by the faculty member (title, organizer,
days, year, certificate evidence). Required in promotion dossiers and CVs; cheap to collect.

### Domain 12 — Evidence & provenance as first-class infrastructure

- `EvidenceLink` wired to **every activity record** (not just SAR parameters)
- every record: `verified_by`, `verified_at`, verifying office — visible to faculty
- verification lifecycle: DRAFT → CLAIMED → QUERIED → VERIFIED / REJECTED
- evidence-requirement enforcement at SAR submit, per record

---

## 4. Consumer matrix — proof the pool covers the future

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

## 5. New app functions (scenario workflows)

| # | Function | What it enables |
|---|---|---|
| 1 | Record-level evidence — attach files/URLs on every register row via existing generic `EvidenceLink` | proof sits on the record; parameter evidence secondary |
| 2 | Verification provenance — verified_by/at/office stamped and visible per record | "who verified this, when" becomes a field, not a mystery |
| 3 | Query loop — verifier's third option besides verify/reject: ask a question; faculty answers/attaches, resubmits; thread preserved | real offices ask before rejecting; cuts friction massively |
| 4 | DOI auto-verification via CrossRef | type DOI → real metadata fetched and compared; fake publications nearly impossible |
| 5 | Per-record evidence enforcement at submit | no proof → doesn't count (WVU rule) |
| 6 | Cross-claim duplicate detection — same DOI / student reg-no / grant number claimed by two faculty → ORIC flag | catches fraud + honest PI/co-PI collisions |
| 7 | Correct verifier routing — teaching/course files → HoD; research/patents/linkages → ORIC; consultancy → ORIC+treasurer; approvals → academics directorate | `VerificationOfficeMap` already exists; needs real config |
| 8 | Declaration at submit — proforma's exact warning ("wrong claims → disqualification with advisory note") + hash-stamped attestation | legal weight at the moment of claiming |
| 9 | Year-round capture nudges — dashboard prompts, semester-end reminders | kills January panic-typing; fresh-memory data quality |
| 10 | HoD course-file marking interface — the 5 A1 marks become authority-awarded during review | implements the proforma's actual instruction |
| 11 | Controlled vocabularies from HEC Staff/Student Dropdown Codes | zero-transform export to HEC templates later |

---

## 6. Collection strategy — deep data without burying faculty

1. **Semester rhythm for teaching** — teaching + course-file capture happens twice a year per course; small repeated effort beats annual panic. Dashboard nudges at semester end.
2. **Office-sourced where the paper already exists** — ORIC holds grant files; departments hold timetables; QEC holds evaluation scores. Long-term: import channels. Short-term: those offices are the verifiers.
3. **Machine verification wherever possible** — DOI→CrossRef, NCBI accession format, ISBN lookup. Each removes human verification load.
4. **Controlled vocabularies everywhere** — typing less, matching more.
5. **Progressive enforcement** — year 1: collect everything, verify SAR-critical fields; year 2+: tighten evidence requirements as the pool matures.

---

## 7. Build order (SAR-impact first)

| Step | Work | Why first |
|---|---|---|
| 1 | Record-level evidence + verification provenance (functions 1–2) | foundation; everything builds on it; infrastructure already exists |
| 2 | TeachingAssignment register + auto-computed A1 credit hours | biggest SAR hole (18 marks typed blind) + biggest future payload (HES/QEC) |
| 3 | Supervision depth fields + student-article linkage + comprehensive gate | most complex proforma rules become enforceable |
| 4 | Publication types for D5–D8 + ISBN/ISSN + CrossRef verify | kills last flat numbers in D; anti-fraud automation |
| 5 | Query loop + correct office routing config | workflow quality |
| 6 | Depth fields for B (grants/consultancy/awards), C (patents/NCBI/startups), E (approvals) | section completion |
| 7 | HoD course-file marking + authority-awarded A1 marks | proforma fidelity |
| 8 | Missing proforma rules: proportionate A for year-1/2, TTS year-in-designation, G delegation rules, F duration gates, international derivation | correctness completion |
| 9 | Domain extensions for future reports: promotion history, professional service, faculty development, HEC vocabularies | data-pool completion — the multi-report enabler |
| 10 | First additional report generator: HEC HES Faculty Detail export | proof of the multi-report thesis |

---

## 8. Sources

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
