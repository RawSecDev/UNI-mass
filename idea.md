# UNI-MASS — Complete Product Idea, Architecture, Build Status, and Reimplementation Guide

> **Purpose of this file:** this is a complete handover brief. It explains what UNI-MASS is, why it exists, what was planned, what has already been built, how the workflows operate, what data model and architecture are used, what is verified, what remains incomplete, and how another AI/engineering team should continue or recreate the system.
>
> Project root documents that complement this file:
>
> - `PLAN_V2_CUSTOM.md` — original custom-build plan
> - `MASTER_PLAN.md` — tender/product decision document
> - `multi-reports.md` — datapool and multi-report blueprint
> - `STATUS.md` — historical engineering status
> - `UNI-MASS-FEATURES.md` — feature/security dossier
> - `README.md` — quick start
> - `AGENTS.md` — project-specific implementation rules

---

# 1. Product idea in one paragraph

**UNI-MASS** means **University Management, Appraisal & Services Suite**. It is a multi-tenant SaaS platform for universities that turns faculty data into a single verified datapool and reuses that data across appraisals, institutional reports, accreditation evidence, CVs, promotion dossiers, quality-enhancement reports, and authority workflows. The first deeply implemented workflow is the **SAR — Self-Assessment Report / annual faculty appraisal** — but the long-term product is broader: a university operating system where faculty enter data once, evidence is verified once, and every downstream report is generated instead of manually reassembled.

The core idea is:

> **Do not make faculty repeatedly fill separate forms for SAR, CV, HEC, QEC, PEC, PREE, promotion, tenure, ORIC, and accreditation. Capture verified activity once in a structured datapool, attach evidence, then generate all outputs from that source of truth.**

---

# 2. The original problem

Universities currently depend on fragmented, manual, paper-like processes:

1. Faculty repeatedly type the same publications, grants, teaching, supervision, service, and qualifications into different forms.
2. SAR/appraisal forms are manually prepared and manually routed to HoD, Dean, and VC.
3. Evidence is scattered across email, USB drives, shared folders, and paper files.
4. ORIC, QEC, Registrar, Deans, and faculty maintain separate spreadsheets.
5. Institutional reports for HEC/QEC/PEC/PREE/accreditation are manually compiled under deadline pressure.
6. There is no reliable chain showing who claimed what, who verified it, what evidence supported it, and when it was locked.
7. Data cannot be trusted because self-entered and verified data are mixed.
8. CVs and promotion dossiers are manually written and often inconsistent with official records.
9. Universities lack a tenant-safe SaaS platform that can serve multiple institutions without mixing their data.

UNI-MASS was designed to solve these problems as one integrated platform.

---

# 3. Product vision

## 3.1 Short-term vision

Digitize the complete SAR/appraisal process faithfully:

- faculty draft SAR;
- verified datapool prefills activity sections;
- faculty adds context and evidence;
- HoD verifies and writes confidential pen picture G1;
- Dean verifies/scores and writes G2;
- VC approves/writes G3 or final G as configured;
- system calculates grades, increments, appreciation letters, and eligibility;
- final SAR is locked with a tamper-evident snapshot.

## 3.2 Medium-term vision

Use the same verified datapool for:

- faculty CV generation in multiple formats;
- ORIC research/verification registers;
- QEC course-file and program self-assessment evidence;
- HEC HES faculty data workbooks;
- PREE/program-review workbooks;
- RIPE/IPER institutional portfolios;
- TTS/promotion dossiers;
- authority dashboards and efficiency reports.

## 3.3 Long-term vision

Become a multi-university SaaS platform with:

- tenant-isolated universities;
- platform-owner console;
- configurable workflows and appraisal templates;
- configurable program/course/PLO structures;
- evidence repository;
- audit chain;
- report marketplace/exports;
- integrations with ORCID/Crossref/student information systems;
- optional ERP-lite/lab/HR extensions.

---

# 4. Important product decision

A major decision was made early:

> **Do not use Frappe/ERPNext. Build the product custom.**

Reasons:

- the SAR/appraisal rules are highly specific;
- workflows require configurable authority chains;
- data needs tenant isolation and verified/unverified separation;
- report generation is central, not an afterthought;
- the team needed full control over schema, APIs, UI, audit, evidence, and scoring.

Therefore the system is a fully custom Django + Next.js application.

---

# 5. Technology stack

## 5.1 Backend

- Python
- Django 6.x
- Django REST Framework
- SimpleJWT authentication
- PostgreSQL for real deployment
- SQLite possible for quick local development
- Celery + Redis for background jobs
- WeasyPrint for PDF generation
- python-docx for Word/DOCX generation
- openpyxl for Excel/XLSX generation
- django-storages/S3-compatible private evidence storage optional
- drf-spectacular/OpenAPI support

Backend directory:

```text
backend/
  config/
  apps/
    accounts/
    audit/
    core/
    evidence/
    forms/
    notifications/
    org/
    oric/
    people/
    sar/
    workflow/
    workspace/
```

## 5.2 Frontend

- Next.js App Router
- React
- TypeScript
- custom UNI-MASS design system using `--um-*` CSS tokens
- dark/light theme support
- Vitest + Testing Library component tests

Frontend directory:

```text
frontend/
  app/
    page.tsx                  faculty dashboard
    login/
    claim/
    profile/
    events/                   datapool entry
    oric/                     ORIC register/verification surface
    sar/                      SAR workflow UI
    pending/                  authority inbox
    reports/                  tenant reports/efficiency exports
    directory/                employee directory + flexible user creation
    admin/                    admin surfaces
    admin/programs/           academic configuration
    admin/workflows/          workflow configuration
    platform/                 platform-owner console
    platform/reports/         cross-tenant reporting
    workspace/                calendar/day workspace
```

## 5.3 Infrastructure

- Docker Compose
- PostgreSQL container
- Redis container
- API container
- Celery worker container
- Next.js web container
- optional MinIO/S3 evidence storage profile

Main compose services:

```text
postgres
redis
api
worker
web
minio (optional profile)
```

---

# 6. High-level architecture

## 6.1 Three-tier SaaS model

The intended SaaS structure is:

### Tier 1 — Platform owner

Platform owner is tenant-less and operates the SaaS:

- creates universities/tenants;
- monitors tenant status;
- impersonates/supports tenants where appropriate;
- views cross-tenant operational reports;
- generates tenant-level outputs;
- does not normally enter university academic data.

Current platform owner test login after the clean reset:

```text
owner@test.dev / Test@12345
```

### Tier 2 — University tenant administration

Each university has its own tenant-scoped:

- admins;
- registrar/HR;
- ORIC officers;
- academic structure;
- workflow definitions;
- SAR cycles;
- deadlines;
- verification-office mappings;
- report configuration.

Current university admin test login:

```text
admin@north.test / Test@12345
```

### Tier 3 — University users

Tenant users include:

- faculty/staff;
- HoD/chairperson;
- Dean;
- Vice-Chancellor;
- ORIC;
- Registrar;
- auditor/grievance roles reserved/implemented in role vocabulary.

Current North Test University users:

```text
admin@north.test
registrar@north.test
oric@north.test
hod@north.test
dean@north.test
vc@north.test
faculty1@north.test
faculty2@north.test
```

All use local test password:

```text
Test@12345
```

These are fabricated `.test` identities only. Never seed real personal data.

## 6.2 Tenant isolation

Tenant-aware models inherit from `TenantModel` and carry a `tenant` foreign key. Tenant middleware establishes current tenant context from the authenticated user. Querysets normally use tenant-aware managers.

There is also PostgreSQL row-level-security preparation:

- tenant context propagation into PostgreSQL;
- `enable_tenant_rls` management command;
- intended defense-in-depth for production.

Important limitation: RLS is prepared but not fully operational by itself. Production deployment still needs correct least-privileged database roles, activation policy, migration/runtime role separation, and operational testing.

---

# 7. Core conceptual model

## 7.1 The verified datapool

The datapool is the center of the application. It contains structured records such as:

- identity/profile;
- qualifications;
- work experience;
- teaching assignments;
- course files;
- CLO/PLO mappings;
- publications;
- research grants;
- projects;
- patents;
- startups;
- awards;
- supervision;
- outreach;
- consultancy;
- technologies;
- industry linkages;
- invention disclosures;
- professional service;
- faculty development.

Most activity records inherit a common verification state machine:

```text
DRAFT → CLAIMED → VERIFIED
DRAFT → CLAIMED → QUERIED
DRAFT → CLAIMED → REJECTED
```

Only `VERIFIED` rows are supposed to feed high-trust outputs such as:

- SAR prefill;
- CVs;
- HES/QEC/PREE/RIPE outputs;
- TTS dossiers;
- institutional reporting.

## 7.2 Evidence model

Evidence is first-class infrastructure, not an afterthought.

Implemented concepts:

- `EvidenceFile`;
- evidence versions;
- SHA-256/hash-chain concepts;
- generic `EvidenceLink` relationships;
- private authorization-controlled downloads;
- evidence upload during datapool/ORIC record creation;
- row-level evidence URLs for verified records.

Important rule:

> Evidence files must remain private. Do not expose them as public `/media/` URLs.

## 7.3 Audit model

Audit entries are intended to be append-only and hash-chained. They record major state-changing actions:

- SAR submission;
- workflow actions;
- evidence operations;
- verification/rejection;
- profile changes;
- authority actions.

Rule from project notes:

> `apps.audit.AuditEntry` is append-only and hash-chained — never update/delete rows.

---

# 8. Organization and authority model

The organization model includes:

- `Campus`
- `Faculty`
- `OrgUnit`
  - department
  - institute
  - centre
  - college
  - sub-campus
  - office/directorate
- `Post`
- `AuthorityAssignment`
- `AdminAssignment`

Important authority concepts:

- one active holder per post;
- officiating/temporary authority support;
- delegation support;
- role scope from self to university;
- authority resolution through organizational posts rather than only hard-coded usernames.

This allows workflows like:

- route SAR to current HoD of employee's department;
- then to Dean of faculty;
- then to VC role;
- without hardcoding individual people in the workflow engine.

---

# 9. Academic structure and accreditation data

Phase-D functionality added tenant-scoped academic configuration:

- `AcademicProgram`
- canonical `Course`
- `ProgramLearningOutcome` / PLO
- `ProgramEnrollment`
- `ProgramSelfAssessment`
- `AssessmentCriterionResult`
- `CorrectiveAction`
- `TtsEligibilityRule`

These are used for:

- course-file context;
- CLO/PLO mapping;
- QEC self-assessment;
- PREE program review;
- RIPE/IPER portfolio;
- TTS dossier evaluation.

Frontend location:

```text
/admin/programs
```

Tabs include:

- Programs
- Courses
- PLOs
- Enrollment
- QEC assessments
- TTS rules

---

# 10. Workflow engine

The workflow engine is a central custom subsystem.

## 10.1 Main concepts

- `WorkflowDefinition`
- `WorkflowStage`
- `RoutingRule`
- `WorkflowInstance`
- `WorkflowTask`
- `WorkflowAction`
- deadlines/SLA
- delegation
- escalation

## 10.2 Assignee resolution strategies

Implemented vocabulary includes:

- `AUTHORITY_OF_ORG` — holder of a post in subject's org unit;
- `AUTHORITY_OF_FACULTY` — holder of post in subject's faculty;
- `ROLE` — any user with a role;
- `FIXED_USER`;
- `SUPERIOR_OF_PREVIOUS`.

## 10.3 Actions

Workflow stages can allow actions such as:

- `APPROVE`
- `VERIFY`
- `SCORE`
- `COMMENT`
- `RETURN`
- `FORWARD`
- `REJECT`

## 10.4 Status synchronization

Workflow stages can carry a `status_hint` so the subject reflects the current stage:

```text
SUBMITTED → HOD_REVIEW → DEAN_REVIEW → VC_REVIEW → LOCKED
```

Return/reject paths map to states such as `RETURNED` or `DISQUALIFIED` depending on subject semantics.

## 10.5 Authority inbox

Endpoint/UI:

```text
/api/v1/workflow/inbox/
/pending
```

Authorities see tasks currently on their desk, including delegated tasks where applicable.

---

# 11. SAR/appraisal system

SAR is the flagship workflow.

## 11.1 SAR template

The SAR-2026 proforma was encoded as configuration data:

- 7 sections/categories;
- 80 parameters;
- weights;
- caps;
- parameter types;
- evidence requirements;
- manual/activity/authority data-source metadata;
- grade bands;
- increment rules.

Template categories conceptually include:

- A — academics/teaching;
- B — research/funding;
- C — IP/technology;
- D — publications;
- E — activities/outreach;
- F — administration/service;
- G — confidential pen picture.

Exact weights/caps/rules are in:

```text
backend/apps/sar/template2026.py
```

The template is seeded using:

```bash
python manage.py seed_sar2026
```

## 11.2 SAR lifecycle

Typical lifecycle:

```text
DRAFT
  ↓ faculty submits
SUBMITTED / HOD_REVIEW
  ↓ HoD verifies/scores/writes G1
DEAN_REVIEW
  ↓ Dean verifies/scores/writes G2
VC_REVIEW
  ↓ VC approves/writes final pen-picture component
LOCKED
```

Other states include:

- `RETURNED`
- `REOPENED`
- `DISQUALIFIED`

## 11.3 Prefill logic

SAR prefill reads only verified datapool rows and materializes activity-sourced parameters. It is deliberately refreshed before submit so the system does not decide emptiness using stale manually entered state.

Implemented endpoint:

```text
POST /api/v1/sar/sars/{id}/prefill/
```

## 11.4 Scoring

Scoring is config-driven:

- parameter weight × count;
- caps;
- formulas for relevant rows;
- section totals;
- grand total;
- grade-band outcome;
- increment/appreciation/extra-increment outcome.

Scoring endpoint:

```text
GET /api/v1/sar/sars/{id}/score/
```

Scoring configuration belongs in database/config tables, not hard-coded constants.

## 11.5 Evidence gate

Some SAR parameters require evidence. Submission can be blocked unless either:

- evidence is linked directly to the SAR value; or
- the underlying verified activity row has evidence.

## 11.6 Confidential pen picture

Pen-picture inputs are authority-written and confidential. They are not ordinary faculty-editable fields.

Conceptual split:

- HoD/G1;
- Dean/G2;
- VC/G3 or full G depending on employee category/mode.

## 11.7 Locking and snapshot

When a SAR reaches `LOCKED`, the system creates a frozen tamper-evident snapshot and records final outcome data. The final state also contributes to multi-year performance tracking.

## 11.8 Acceptance workflow verified

The automated acceptance suite exercised:

1. faculty SAR prefill;
2. score generation;
3. submit;
4. HoD action;
5. Dean action;
6. VC approval;
7. final `LOCKED` state.

---

# 12. ORIC verification system

ORIC/year-round activity capture uses a family of registers:

- publications;
- research grants;
- projects;
- patents;
- startups;
- awards;
- supervisions;
- outreach;
- consultancies;
- technologies;
- industry linkages;
- invention disclosures;
- teaching assignments;
- course files;
- course CLOs;
- professional service;
- faculty development.

One shared `ActivityViewSet` pattern implements the common lifecycle.

## 12.1 Permissions

Faculty users:

- create their own rows;
- edit draft/rejected/queried rows;
- submit rows for verification.

Verification office users:

- see rows requiring verification;
- verify;
- reject;
- query;
- record verification metadata.

## 12.2 Verification office mapping

`VerificationOfficeMap` determines which office verifies a category. Default is ORIC unless configured otherwise.

## 12.3 Important rules already encoded

Examples:

- only claimed records can normally be verified;
- verified records get `verified_by`, `verified_at`, `verifying_office`;
- consultancy amount validation exists;
- supervision linked-article constraints exist;
- verified MS supervision linked articles can block double-claim behavior;
- duplicate warnings exist for high-risk identifiers.

## 12.4 Frontend

Important pages:

```text
/events   faculty datapool entry
/oric     ORIC/verification-oriented interface
```

The record-entry form supports:

- relation selectors instead of raw UUIDs for key fields;
- evidence upload during creation;
- per-register dynamic fields.

---

# 13. Faculty profile and user provisioning

## 13.1 Employee profile

The employee profile is intended as the HR/master identity source. It includes fields derived from salary-slip/SAR-header needs, such as:

- P.No;
- name;
- designation;
- appointment type;
- BPS grade;
- department/faculty;
- joining/retirement/contract dates;
- CNIC/NTN and payroll-type fields where still present in model;
- contact details;
- qualifications;
- experience;
- designation history;
- service/tenure metadata.

Sensitive fields should be masked or access-controlled. Never expose bank/CNIC-like data casually.

## 13.2 Profile completeness

SAR submission depends on profile completeness. Required core data and at least one qualification/experience row are expected.

## 13.3 Flexible user creation — current testing phase

The user creation process was intentionally relaxed for testing.

Endpoint:

```text
POST /api/v1/people/employees/create_with_account
```

Accessible to admin/registrar-type users.

Minimum payload:

```json
{
  "full_name": "New User Name"
}
```

Optional payload fields include:

```json
{
  "full_name": "New User Name",
  "email": "user@north.test",
  "password": "Test@12345",
  "role": "FACULTY",
  "p_no": "EMP-004",
  "designation": "LECTURER",
  "appointment_type": "BPS_REGULAR",
  "bps_grade": 18,
  "cell": "03000000000"
}
```

If email, password, or P.No are omitted, the system generates them. Default generated password for current test flexibility is:

```text
Test@12345
```

Frontend location:

```text
/directory
```

Click:

```text
+ New user
```

Important: this is intentionally permissive for testing. Before production, strict validation must be restored:

- unique verified email;
- stronger password policy;
- HR approval;
- P.No uniqueness policy;
- designation validation;
- organizational assignment;
- activation/invitation flow;
- audit and notification.

---

# 14. CV generation system

## 14.1 Goal

Faculty CVs should be generated from verified datapool records rather than manually written disconnected documents.

## 14.2 Formats

Three CV formats exist:

1. `academic` — full academic CV;
2. `compact` — short profile/selected output;
3. `dossier` — evidence/promotion/tenure-oriented dossier.

## 14.3 Output types

Each format supports:

- HTML preview;
- PDF download;
- editable Word/DOCX download.

API semantics:

```text
cv_format=academic|compact|dossier
output=html|pdf|docx
```

Faculty endpoint:

```text
GET /api/v1/people/employees/me/cv?cv_format=academic&output=html
```

Platform endpoint:

```text
GET /api/v1/platform/reports/cv/{employee_id}/?cv_format=academic&output=pdf
```

Invalid format/output returns HTTP 400.

## 14.4 Frontend behavior

CV buttons no longer download immediately.

Flow:

1. click Full CV / Compact CV / Dossier CV;
2. system fetches authorized HTML preview;
3. modal opens with rendered CV;
4. user chooses:
   - Download PDF;
   - Download Word;
   - Close.

Locations:

- `/` faculty dashboard;
- `/profile`;
- `/platform/reports` staff rows for owner.

## 14.5 Data included

Depending on format:

- qualifications;
- experience;
- teaching;
- publications;
- supervision;
- grants;
- awards;
- professional service;
- faculty development.

Only verified activity rows should appear.

## 14.6 Verified output matrix

Live Docker verification passed for all combinations:

| Format | HTML | PDF | DOCX |
|---|---:|---:|---:|
| academic | 200 | 200 | 200 |
| compact | 200 | 200 | 200 |
| dossier | 200 | 200 | 200 |

---

# 15. Institutional reporting

Current reporting outputs include several workbook/PDF-style artifacts.

## 15.1 HEC HES workbook

Generates faculty-detail rows and a validation sheet. A previous important bug was fixed: validation information belongs in **System Comments**, not HEC Comments.

Workbook inspection on the clean test dataset showed:

- `Faculty Detail 2023-2025`: 2 data rows, 34 columns;
- `Validation`: 2 rows.

## 15.2 QEC workbook

Projects verified course-file and CLO/PLO data:

- program summary;
- course-file completeness;
- feedback coverage;
- CLO/PLO attainment;
- missing evidence indicators.

## 15.3 PREE workbook

Program-level workbook aligned to eight PSG-2023-style standards:

- mission/objectives/outcomes;
- curriculum;
- facilities;
- advising;
- faculty;
- policies/process control;
- institutional support;
- general requirements.

Includes enrollment, criterion ratings, and corrective actions.

## 15.4 RIPE/IPER workbook

Current output is honestly named a RIPE/IPER portfolio projection. It includes department/faculty distribution and related institutional metrics. It is not yet claimed to be a perfect regulator-final artifact.

## 15.5 TTS dossier

TTS dossier evaluation can use configurable tenant rules (`TtsEligibilityRule`) rather than purely listing evidence.

## 15.6 Report locations

Tenant user report page:

```text
/reports
```

Institutional export buttons are visible only to authorized roles such as:

- ADMIN;
- REGISTRAR;
- ORIC;
- VC;
- DEAN;
- staff.

Platform-owner reporting:

```text
/platform/reports
```

Includes tenant/report selection, SAR generation, TTS, CV actions, HES/QEC/PREE/RIPE workbooks.

Live verification through frontend proxy passed:

| Report | Tenant officer | Platform owner |
|---|---:|---:|
| HES | 200 | 200 |
| QEC | 200 | 200 |
| PREE | 200 | 200 |
| RIPE/IPER | 200 | 200 |

---

# 16. Frontend user journey

## 16.1 Faculty user

Typical journey:

1. log in;
2. land on dashboard `/`;
3. see datapool/verification health and duplicate warnings;
4. use `/events` to add activity records;
5. attach evidence during record creation;
6. submit records for verification;
7. complete `/profile`;
8. use CV preview/download buttons;
9. open `/sar`;
10. prefill SAR from verified data;
11. complete manual/context fields;
12. submit SAR;
13. track returned/locked status.

## 16.2 ORIC user

Typical journey:

1. log in;
2. use `/oric` or datapool register pages;
3. inspect claimed records;
4. verify/query/reject with comments;
5. verified rows become trusted datapool data;
6. generate tenant exports if authorized.

## 16.3 HoD/Dean/VC

Typical journey:

1. log in;
2. open `/pending`;
3. see SAR tasks on desk;
4. verify scores;
5. write confidential pen-picture input;
6. approve/forward/return/reject according to stage permissions;
7. final authority locks SAR.

## 16.4 Registrar/admin

Typical journey:

1. manage employee records;
2. use `/directory` to create users flexibly in current testing phase;
3. configure academic structures under `/admin/programs`;
4. configure workflows under `/admin/workflows`;
5. generate institutional exports.

## 16.5 Platform owner

Typical journey:

1. log in as tenant-less owner;
2. go to `/platform`;
3. inspect tenants;
4. use `/platform/reports`;
5. select a university;
6. inspect staff rows;
7. generate SAR/TTS/CV/workbook outputs;
8. support/impersonate tenant if needed.

---

# 17. Current clean test database state

The database was intentionally reset.

A SQL backup was created before wiping:

```text
backups/unimass-before-reset-20261204-205720.sql
```

Then all old rows/users were removed using Django `flush` in the live Docker PostgreSQL database.

Current tenant:

```text
north-test — North Test University
```

Old removed datasets included:

- `demo-uni`;
- `south-test`;
- all prior users/records.

Current user count after flexible-endpoint verification may include the extra generated user `EMP-003`, but the base clean set is:

- 1 platform owner;
- 8 tenant users;
- fabricated data only.

## 17.1 Seeded academic structure

Per fresh university seed:

- main campus;
- Faculty of Computing;
- Department of Computer Science;
- dean office;
- HoD/Dean/VC posts and authority assignments;
- BS Computer Science program;
- course `CS-401 Software Quality Assurance`;
- PLO-1/PLO-2;
- enrollment rows;
- QEC assessment;
- criterion result;
- corrective action;
- TTS rule;
- SAR template/cycle/deadlines;
- SAR HoD→Dean→VC workflow.

## 17.2 Seeded datapool volume

For the original two-tenant acceptance dataset, each university had:

- 23 total activity records;
- 20 verified;
- 2 claimed;
- 1 draft;
- 20 verified rows with evidence references.

The current clean database contains the North equivalent only.

## 17.3 SAR live prefill result

A live test against North faculty1 produced:

```text
created: 11
updated: 0
grand score: 25.4
```

Section breakdown example:

```text
A: 4.5 / 40
B: 5.4 / 15
C: 7.0 / 7
D: 4.0 / 13
E: 4.5 / 5
F: 0.0 / 10
G: 0.0 / 10
```

The low grade is expected because manual and authority sections are not yet filled. The important part is that verified activity data prefills and scores correctly.

---

# 18. Main API map

Important endpoints include:

## Authentication/accounts

```text
POST /api/v1/auth/token/
POST /api/v1/auth/token/refresh/
GET  /api/v1/accounts/me
POST /api/v1/accounts/claim/start/
POST /api/v1/accounts/claim/verify/
```

## People/directory

```text
GET  /api/v1/people/employees/
GET  /api/v1/people/employees/me/
POST /api/v1/people/employees/create_with_account
GET  /api/v1/people/employees/me/cv
```

## ORIC/data pool

Examples:

```text
/api/v1/oric/publications/
/api/v1/oric/grants/
/api/v1/oric/projects/
/api/v1/oric/patents/
/api/v1/oric/startups/
/api/v1/oric/awards/
/api/v1/oric/supervisions/
/api/v1/oric/outreach/
/api/v1/oric/consultancies/
/api/v1/oric/technologies/
/api/v1/oric/linkages/
/api/v1/oric/disclosures/
/api/v1/oric/teaching/
/api/v1/oric/coursefiles/
/api/v1/oric/courseclos/
/api/v1/oric/profservice/
/api/v1/oric/facdev/
```

Common actions:

```text
POST {id}/submit/
POST {id}/verify/
POST {id}/query/
POST {id}/reject/   (where implemented/available)
```

## SAR

```text
GET/POST /api/v1/sar/sars/
GET      /api/v1/sar/sars/{id}/
POST     /api/v1/sar/sars/{id}/save_values/
POST     /api/v1/sar/sars/{id}/prefill/
GET      /api/v1/sar/sars/{id}/score/
POST     /api/v1/sar/sars/{id}/submit/
POST     /api/v1/sar/sars/{id}/save_verified/
POST     /api/v1/sar/sars/{id}/pen_picture/
GET      /api/v1/sar/cycles/
GET      /api/v1/sar/templates/
```

## Workflow

```text
GET  /api/v1/workflow/inbox/
POST /api/v1/workflow/inbox/{task_id}/act/
GET  /api/v1/workflow/definitions/
```

## Tenant/platform

```text
GET /api/v1/platform/tenants/
GET /api/v1/platform/staff/
GET /api/v1/platform/reports/cv/{employee_id}/
GET /api/v1/platform/reports/tenant/{report}/
```

## Tenant reports

```text
GET /api/v1/reports/tenant/hes/
GET /api/v1/reports/tenant/qec/
GET /api/v1/reports/tenant/pree/
GET /api/v1/reports/tenant/ripe/
```

---

# 19. Testing and verification achieved so far

## 19.1 Backend tests

At the completion of the CV/acceptance phase:

```text
95 backend tests passed
```

The focused acceptance/reporting suite contained:

```text
11 tests passed
```

Coverage included:

- login;
- tenant identity;
- tenant isolation;
- owner console endpoints;
- tenant export permissions;
- faculty CV outputs;
- platform CV outputs;
- invalid CV validation;
- publication create/submit/verify;
- cross-tenant publication invisibility;
- SAR prefill;
- SAR scoring;
- SAR submit;
- HoD/Dean/VC workflow;
- final locked status.

## 19.2 Frontend tests

At the same milestone:

```text
4 frontend component tests passed
```

Coverage included:

- register form rendering;
- evidence input visibility;
- draft save action;
- CV preview before download;
- PDF/Word download actions;
- platform-specific CV endpoint use.

## 19.3 Frontend build/typecheck

Verified:

- TypeScript typecheck passed;
- production build passed;
- all 23 routes built.

## 19.4 Live Docker verification

Verified through the real frontend proxy on port 3000:

- role login matrix for all North test roles: 200;
- CV matrix: 9/9 combinations 200;
- HES/QEC/PREE/RIPE exports: 200;
- platform-owner endpoints: 200;
- flexible user creation endpoint: 201.

---

# 20. Important bugs already found and fixed

A partial but important list:

1. `format=` conflicted with DRF's reserved format negotiation parameter. Solution: use `cv_format=` instead.
2. Docker API image lacked native WeasyPrint/Pango/GObject libraries. Solution: install native dependencies in `backend/Dockerfile`.
3. Frontend Docker image served stale code because build artifacts/context polluted Docker caching. Solution: `.dockerignore` and proper rebuild.
4. Docker PostgreSQL database initially lacked new migrations because migrations had only been applied to local SQLite. Solution: migrate inside Docker.
5. `python-docx` was missing from the Docker image. Solution: add to requirements and rebuild.
6. CV award mapping used nonexistent `awarding_body`/`scope`; actual model fields are `body`/`level`.
7. HES additional-charge mapping used nonexistent `post.name`; actual field is `post.title`.
8. Invalid CV parameters silently fell back; now return HTTP 400.
9. ORIC pagination had unordered-queryset warnings; deterministic ordering added.
10. HES validation placement was corrected to System Comments rather than HEC Comments.
11. Platform-owner dashboard fired unnecessary employee-profile calls and produced misleading 404 noise; frontend navigation/request flow was adjusted.
12. Logged-out/no-token API calls were made before redirect; frontend now redirects earlier.
13. Raw UUID selectors in data-entry UX were partially replaced with relation selectors.
14. Evidence-link stale serialization after upload/linking was fixed.
15. SAR empty-submit behavior was corrected to refresh activity-sourced values before deciding emptiness.

---

# 21. Security and trust design

## 21.1 Implemented/intended controls

- JWT auth;
- role/scope model;
- tenant-aware query filtering;
- platform owner separated from tenant users;
- evidence privacy/authorization;
- audit entries;
- verification separation between claimed and verified data;
- confidential authority pen-picture logic;
- production settings validation:
  - no default secret key with `DEBUG=0`;
  - no wildcard `ALLOWED_HOSTS` with `DEBUG=0`;
  - secure cookies;
  - HSTS;
  - nosniff;
  - frame denial.

## 21.2 Important rules

- never commit secrets;
- never expose private evidence publicly;
- do not log sensitive CNIC/bank fields;
- treat audit entries as append-only;
- scoring rules belong in config tables;
- fabricated test identities only.

## 21.3 Known production gaps

- flexible user creation is currently too permissive for production;
- field-level encryption for CNIC/bank-like data is not complete;
- RLS activation is not operationally complete;
- refresh-token hardening/rotation may need improvement;
- exports are synchronous and may need Celery-backed jobs for large tenants;
- no full virus-scanning pipeline for evidence yet;
- no complete browser E2E suite yet.

---

# 22. Operational commands

## 22.1 Local backend

```bash
cd backend
uv venv .venv
uv pip install -p .venv -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py runserver 8001
```

## 22.2 Frontend

```bash
cd frontend
npm install
npm run dev
```

## 22.3 Docker

```bash
docker compose up --build
```

Useful rebuilds:

```bash
docker compose build api
docker compose build web
docker compose up -d --force-recreate api web worker
```

## 22.4 Seed current clean North-only test data

```bash
docker exec uni-mass-api-1 python manage.py flush --noinput
docker exec uni-mass-api-1 python manage.py create_platform_owner \
  --email owner@test.dev \
  --password 'Test@12345' \
  --username owner
docker exec uni-mass-api-1 python manage.py seed_acceptance_demo --single north
```

Warning: `flush` destroys all rows. Use only for test/reset environments.

## 22.5 Tests

Backend:

```bash
cd backend
.venv/bin/python manage.py test
```

Focused acceptance:

```bash
.venv/bin/python manage.py test apps.core.tests.test_acceptance_flows
```

Frontend:

```bash
cd frontend
npm run typecheck
npm run test
npm run build
```

---

# 23. Current Git milestone commits

Important recent local commits, newest first:

```text
87ed294 Reset test data and simplify user provisioning
6bfdae2 Add CV previews, Word exports, and acceptance coverage
0a77f1a Reduce expected auth and empty-profile console noise
8d5c201 Fix Docker PDF generation and CV download routing
9e51d85 Exclude frontend build artifacts from Docker context
2484db7 Expose tenant reports and academic configuration in the UI
c927564 Harden the datapool SaaS and expand institutional reporting
```

Nothing has been pushed unless the user does so separately.

---

# 24. What is genuinely achieved so far

The project is no longer just an idea. The following are real implemented capabilities:

1. custom Django/DRF backend;
2. custom Next.js frontend;
3. multi-tenant architecture foundation;
4. tenant-aware data isolation;
5. platform-owner console;
6. university tenant admin concept;
7. user roles and authority assignments;
8. configurable workflow engine;
9. HoD→Dean→VC SAR chain;
10. SAR 2026 template encoded as data;
11. SAR prefill from verified datapool;
12. SAR scoring and outcome calculation;
13. evidence-aware submit checks;
14. workflow inbox/actions;
15. ORIC verification lifecycle;
16. evidence upload/linking foundation;
17. employee profile system;
18. academic program/course/PLO configuration;
19. QEC/PREE/HES/RIPE workbook generation;
20. configurable TTS rule foundation;
21. three CV formats;
22. HTML preview + PDF + DOCX downloads;
23. fabricated multi-role test data;
24. acceptance-level automated tests;
25. Docker deployment stack;
26. CI foundation.

---

# 25. What is not finished / honest limitations

These must not be hidden from another AI or engineer:

1. **Production security is not complete.** Flexible user creation is currently intentionally relaxed.
2. **RLS is prepared but not fully operational.**
3. **Exports are synchronous.** Large tenants need background export jobs.
4. **No full student information system integration.**
5. **Frontend tests are component-level, not complete browser E2E.**
6. **No complete bulk import/clone workflow** for timetables, course files, or prior-year data.
7. **PEC report support is still incomplete/placeholder.**
8. **RIPE/IPER is a projection, not necessarily final regulator formatting.**
9. **Evidence storage needs stronger production hardening** such as malware scanning, retention policy, and presigned cloud workflows.
10. **Audit-chain operational verification exists conceptually but should be revalidated before production.**
11. **No full production backup/restore drill.**
12. **No full accessibility audit.**
13. **No final production tenant onboarding/invitation flow.**
14. **Data-entry UX still needs polish** despite selector improvements.
15. **Some report formats need domain expert review** against official current templates.

---

# 26. Recommended next development priorities

## Priority 1 — stabilize current core

- run browser-based end-to-end tests with Playwright;
- verify every major UI page as each role;
- add stricter user-creation mode behind a feature flag;
- add user invitation/reset-password flow;
- validate SAR authority UI end-to-end visually;
- add loading/empty/error states consistently.

## Priority 2 — data-entry and verification UX

- improve datapool tables with filters/status chips;
- add bulk verification;
- add duplicate-resolution UI;
- add record detail drawers;
- improve evidence preview/download;
- add autosave/status indicators.

## Priority 3 — workflow/SAR polish

- authority score-entry UI validation;
- clear return/reopen workflow UX;
- deadline countdowns;
- delegation management UI;
- SAR PDF/result certificate completion;
- workflow visual designer improvements.

## Priority 4 — reporting correctness

- review HES/QEC/PREE/RIPE workbooks with actual institutional/QEC experts;
- map exact current official templates;
- add export audit metadata;
- asynchronous export jobs with progress and download history;
- implement real PEC support or explicitly remove placeholder.

## Priority 5 — production hardening

- strict user provisioning;
- invitation/activation flow;
- encrypt sensitive fields;
- complete RLS deployment;
- backup/restore automation;
- malware scanning for evidence;
- audit-chain verification job;
- monitoring/Sentry/logging;
- rate-limit/security review.

---

# 27. Guidance for another AI continuing this project

If another AI is asked to continue or recreate this app, it should follow these instructions:

1. **Read this file first**, then inspect:
   - `README.md`
   - `AGENTS.md`
   - `MASTER_PLAN.md`
   - `multi-reports.md`
   - `backend/apps/sar/template2026.py`
   - `backend/apps/core/reporting.py`
   - `backend/apps/oric/models.py`
   - `backend/apps/workflow/services.py`
2. **Do not reintroduce Frappe.** This is deliberately a custom Django/Next.js build.
3. **Do not treat unverified rows as trusted output.** Only verified datapool rows should feed SAR/CV/official reports unless a report explicitly labels claimed/unverified data.
4. **Do not weaken tenant isolation.** Every tenant-scoped feature must consider cross-tenant leakage.
5. **Do not make evidence public.**
6. **Do not hard-code scoring rules.** Use config tables/templates.
7. **Do not seed real personal data.** Use fabricated `.test` identities.
8. **Do not assume UI files in host are live in Docker.** Rebuild the web image or inspect the container.
9. **Do not use `?format=` for custom output selection in DRF.** It conflicts with format negotiation. Use explicit names like `cv_format` and `output`.
10. **After backend changes, run migrations and tests in the same database environment the app is actually using.** Docker PostgreSQL and local SQLite can diverge.
11. **When changing reports, inspect actual generated workbook contents, not just HTTP 200.**
12. **When changing CV output, verify all three formats × html/pdf/docx.**
13. **When changing SAR, test prefill → score → submit → HoD → Dean → VC → locked.**
14. **When changing user creation, consider both current testing convenience and future strict production mode.**

---

# 28. Quick current demo script

Use this sequence to demonstrate the system:

## A. Platform owner

```text
Login: owner@test.dev / Test@12345
Open: /platform
Open: /platform/reports
Select: North Test University
Show: staff rows, CV buttons, TTS, SAR, HES/QEC/PREE/RIPE reports
```

## B. Faculty

```text
Login: faculty1@north.test / Test@12345
Open: /
Show: dashboard + CV buttons
Click: Full CV
Show: HTML preview modal
Then: Download PDF or Download Word
Open: /events
Show: datapool entry + evidence upload + selectors
Open: /sar
Run prefill and show generated score
```

## C. ORIC

```text
Login: oric@north.test / Test@12345
Open: /oric
Show: claimed/verified rows
Verify or query a claimed row
Open: /reports
Download HES/QEC/PREE/RIPE workbooks
```

## D. HoD/Dean/VC

```text
Login: hod@north.test / Test@12345
Open: /pending
Show: SAR task when faculty submits
Act: VERIFY/FORWARD as allowed
Then login as dean@north.test and vc@north.test to continue chain
```

## E. Admin/Registrar

```text
Login: admin@north.test / Test@12345
Open: /directory
Click: + New user
Create a user with only full name
Show generated credentials
Open: /admin/programs
Show programs/courses/PLOs/enrollment/QEC/TTS rules
```

---

# 29. Final summary

UNI-MASS is intended to become a trusted university operating system built around a verified faculty datapool. The original urgent deliverable was SAR digitization, but the correct long-term architecture is bigger: capture once, verify once, reuse everywhere. The project already has a working custom backend/frontend stack, tenant-aware foundations, workflow engine, SAR lifecycle, ORIC verification, evidence model, academic configuration, institutional workbooks, multi-format CV generation, Docker deployment, acceptance tests, and a clean fabricated test university.

The next phase should focus less on adding entirely new modules and more on hardening, usability, correctness review, browser end-to-end testing, production-grade user provisioning, asynchronous reporting, and regulator-template validation.
