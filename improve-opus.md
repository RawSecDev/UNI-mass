# UNI-MASS — Audit & Improvement Plan (Opus review, 2026-12-05)

> Scope: a full read of `idea.md`, then a check of the code against it, with a focus on the
> **datapool**, the "capture once, verify once, reuse everywhere" store that every report reads.
> Every finding marked **[CONFIRMED]** was reproduced against the running code with a probe test,
> not just found by reading.
>
> Baseline before changes: **95/95 backend tests passing**. After changes: **100/100**.

---

## 0. Executive summary

The product idea is strong. The foundations are mostly in place: tenant-scoped models, a verification
state machine, a **data-driven SAR spec language** (`resolve_activity`), evidence links, and an audit
model. But the audit found **four critical defects that broke the datapool's core promise**:
data can be trusted, isolated per university, and audited. All four are now fixed and covered by
regression tests (section 1).

The bigger strategic gap is architectural. **Today every report is hand-coded Python that re-derives
data in its own way** (`apps/core/reporting.py`). Each new report (PEC, HEC annual, ORIC KPI, NAHE,
rankings) means new code, new ad-hoc rules, and new inconsistencies. To reach the stated target, a
datapool that can generate *many* reports, the system needs a **semantic layer**: canonical periods,
controlled vocabularies, immutable verified versions, a metric/dataset registry, and report
definitions stored as configuration. Section 3 gives the target design. Section 5 gives a phased
roadmap.

---

## 1. Fixes applied in this session (with tests)

All fixes are small and targeted. New regression suite: `backend/apps/core/tests/test_datapool_integrity.py` (5 tests).

| # | Severity | Defect [CONFIRMED] | Fix |
|---|---|---|---|
| F1 | **Critical: cross-tenant data leak** | `TenantMiddleware` only resolved the user from the `Authorization` header. DRF's `CookieJWTAuthentication` also accepts the `unimass_access` **cookie** on GET. A cookie-only GET was therefore authenticated in the view but ran with **no tenant filter**. Probe: `admin@north.test` listed `SOUTH-0001/0002` employees, CNIC included. Browser downloads (`<a href>` to CV/evidence/exports) use exactly this path. | Middleware now uses the same `CookieJWTAuthentication` and checks for the cookie (`apps/core/tenancy.py`). |
| F2 | **Critical: datapool integrity** | Faculty could `PATCH`/`DELETE` their own **VERIFIED** (and CLAIMED) records. The row stayed `VERIFIED` with the tampered values. Probe: `impact_factor 99.00`, `title "tampered"`, still VERIFIED, and it would feed SAR, CV and HES. `idea.md §12.1` says only draft/rejected/queried rows are editable, but nothing enforced this. | `ActivityViewSet.perform_update` / `perform_destroy` now raise 403 unless the status is DRAFT, REJECTED or QUERIED (`apps/oric/views.py`). To amend a verified row, the office first queries or rejects it. |
| F3 | High: verification lifecycle | `reject` accepted any status, including VERIFIED. It also left `verified_by`/`verified_at` populated, so a row could be REJECTED and still carry verifier metadata. | `reject` now only accepts CLAIMED, matching `verify` and `query`. |
| F4 | **Critical: audit chain was not a chain** | `AuditEntry.save()` used `order_by("-created_at").last()`, which returns the **oldest** row. Every entry pointed at entry #1. It also used the tenant-filtered manager, while `verify_audit` walks the global log, so tenant entries could never verify. | Uses `all_objects.order_by("-created_at", "-pk").first()`, giving one global linear chain that matches `verify_audit`. |
| F5 | High: PII exposure | `EmployeeSerializer` (`fields="__all__"`) was used for **list** responses to HR/Admin. That sent CNIC, NTN and bank details for every employee, which breaks the AGENTS.md rule "mask in list serializers". | `list` always uses `EmployeePublicSerializer`. Full detail stays on `retrieve`, which is already PII-access-logged. |
| F6 | Medium: accountability | Platform-owner impersonation issued a 2-hour tenant-admin token with **no audit entry**. | Now logs `TENANT_IMPERSONATE` (owner, tenant, target, IP). |

**Operational follow-up you need to decide on (not run by me, because it rewrites rows):**
existing databases (local SQLite, Docker Postgres) hold audit rows written with the broken linking.
`python manage.py verify_audit` will report a BREAK. Re-chaining needs
`python manage.py verify_audit --repair --yes`. It writes an `AUDIT_REPAIR` event, but it rewrites
historical hashes, so take a backup first and decide whether this is acceptable for your environment.

**Test-flow note:** the frontend must not offer Edit or Delete on CLAIMED or VERIFIED rows. These
now return 403 with an explanatory message.

---

## 2. Remaining findings

### 2.1 Security & tenancy

| ID | Severity | Finding | Where | Recommendation |
|---|---|---|---|---|
| S1 | High | Access and refresh JWTs live in `localStorage` **and** in non-HttpOnly cookies, so any XSS can steal them. The refresh token also lives in a cookie readable by JS. | `frontend/lib/api.ts` | Move to HttpOnly, Secure, SameSite=Strict cookies set by the backend (or a Next route handler). Keep the access token in memory only. Set `BLACKLIST_AFTER_ROTATION=True` and add `token_blacklist`. |
| S2 | High | `create_with_account` defaults every password to `Test@12345`, with no environment gate. | `apps/people/views.py` | Gate the permissive path behind `ALLOW_TEST_PROVISIONING` (default off when `DEBUG=0`). In strict mode, issue a one-time invitation or activation link and never a known password. |
| S3 | High | Tenant `status` (SUSPENDED/EXPIRED) and `subscription_expires` are stored but **never enforced**. Only `is_active` is checked. | `apps/core/tenancy.py` | Enforce `status in (TRIAL, ACTIVE) and (subscription_expires is None or >= today)`. Allow read-only export for EXPIRED tenants if that is the business rule. |
| S4 | High | Institutional exports (HES contains **unmasked CNIC for all faculty**) and CV/TTS generation are **not audited**. | `apps/core/views.py`, `platform_views.py` | Every export should create a `ReportRun` row (see §3.6) plus an audit entry: who, what, when, filters, and the output SHA-256. |
| S5 | Medium | Evidence MIME allow-list trusts the client-declared `content_type`. There is no magic-byte sniffing and no AV scan. | `apps/evidence/views.py` | Sniff with `python-magic` or `filetype`. Add a ClamAV scan as a Celery task. Quarantine files until clean. |
| S6 | Medium | `user.is_staff` means "can verify every register / view all evidence" inside a tenant. This mixes the Django-admin flag with business authority. | `oric/views.py`, `evidence/views.py` | Use explicit roles only. Keep `is_staff` for Django admin. |
| S7 | Medium | The ORIC role can download **any** linked evidence in the tenant, including SAR-only personal evidence. | `evidence/views.py::_can_view` | Scope ORIC to evidence linked to `oric.*` records. |
| S8 | Medium | The audit chain has a race: two concurrent writes can read the same `last` and fork the chain. | `audit/models.py` | Serialize with `select_for_update` on a single chain-tip row (Postgres advisory lock), or chain per tenant with a per-tenant tip row. |
| S9 | Medium | `PublicationAuthor` is a plain `models.Model` with no tenant column. This is safe today because it is reached only through Publication, but RLS cannot protect it. | `oric/models.py` | Make it `TenantModel`. |
| S10 | Low | CSV export writes raw cell values, so CSV/formula injection is possible (`=HYPERLINK(...)` in a title). | `ActivityViewSet.export` | Prefix values starting with `= + - @` with `'`. |
| S11 | Info | Checked: `.env*` files are gitignored and have never been committed (`git log --all -- .env .env.local` is empty). | root | No action. Keep secrets in `.env` only. |

### 2.2 Datapool trust & data-model gaps (the core of your target)

| ID | Finding | Why it blocks multi-report generation |
|---|---|---|
| D1 | **Profile domains are unverified.** `Qualification`, `Experience`, `DesignationHistory` and `Training` are plain `TenantModel` with no status, no verifier and no evidence gate, yet they feed HES, CV and TTS. `idea.md §27.3` says unverified rows must never feed official outputs. | HES "highest degree", TTS "post-PhD years" and CV qualifications are self-declared but presented as verified. |
| D2 | **Time is stored as `year: int` only.** Most registers have no start/end date. There is no academic-year, fiscal-year (Jul–Jun, which HEC uses) or semester entity. SAR filters on `period_to.year`. HES headers hard-code "FY 2023-24 / 2024-25". | Reports with different periods (FY, academic year, calendar year, 5-year TTS window, accreditation cycle) cannot be produced correctly from the same rows. |
| D3 | **No controlled vocabularies.** Only `status` has `choices` in `oric/models.py`. `level`, `role`, `kind`, `pub_type`, `term`, `incubator`, `author_position`, `stage` and others are free `CharField`s. The SAR engine has to use `__iexact`, and `_degree_type()` parses degree names out of free text. | The same fact gets spelled five ways, every report needs its own normalisation code, and counts drift between reports. |
| D4 | **No versioning of verified data.** Verification just changes `status` in place. There is no record of what was verified, by whom, against which evidence hash, or what changed later. | A locked SAR, a submitted HES file and a later CV can silently disagree, and you cannot prove which values a regulator received. |
| D5 | **Multi-author and shared records are duplicated per employee.** `Publication` belongs to one `employee`, and `PublicationAuthor` holds names only. Two faculty co-authoring one paper means two rows. | Institutional totals (ORIC KPI, rankings, RIPE) double-count, and DOI duplicate detection is reported as a warning rather than modelled. Grants with Co-PIs have the same problem. |
| D6 | **Report logic is hand-coded per report.** `reporting.py` hard-codes "Main Campus", "Full Time", FY columns, degree ranking and per-report filters. Only SAR uses a data-driven spec (`FormParameter.source_spec` → `resolve_activity`). | Every new report is a development project. This works against the "generate all outputs from the pool" product promise. |
| D7 | **No data-quality layer.** HES validation exists only inside the HES exporter. There is no per-employee or per-report readiness score and no rules table. | Officers find gaps only when they export, under deadline. |
| D8 | **No report run history or reproducibility.** Exports are synchronous HTTP responses with no stored artifact, parameters, data snapshot or hash. Only `ReportSchedule` exists, and only for SAR. | You cannot answer "what exactly did we send HEC on 12 Oct?" |
| D9 | **Org and employment history is not time-versioned.** `Employee.org_unit` and `designation` are current-only. `DesignationHistory` exists, but reports do not use it. | Reports for past periods show today's department and designation. |
| D10 | **The money unit is implied** (`amount_million`, `turnover_million`) with no currency field. | Foreign grants (USD/EUR) and HEC reports in PKR cannot be reconciled. |
| D11 | **Student-side data is minimal** (`ProgramEnrollment` aggregates only, with no student or graduate records). | PEC/PREE/QEC criteria on graduate outcomes, employability and student feedback cannot be generated without bulk import. |

### 2.3 Code quality / engineering

- **Lint debt:** `ruff check backend` reports dozens of pre-existing issues (unused imports, multiple imports per line, `;` statements in `reporting.py`). Fix these and add ruff to CI as a blocking step.
- **Spreadsheet column width** is computed with `max(len(...))` over every cell. That is O(rows×cols) on large tenants, which is fine today but should move into the async report job.
- **Workbook generation runs inside the request.** Large tenants will hit proxy timeouts (Vercel/Render). Move it to Celery (§3.6).
- **`urls.W005` duplicate `admin` namespace** warning appears on every run. The Django admin and the custom admin routes collide, so rename one of them.
- **N+1 queries in reports:** `_current_additional_charge` runs one query per employee, and RIPE runs `emp.teaching.filter(...)` per employee. Prefetch these.
- **Frontend tests:** there are only 4 component tests. Add Playwright E2E for the 5 demo journeys in `idea.md §28`.
- **Docs drift:** `idea.md` claims guarantees (hash chain, verified-only outputs, locked verified rows) that the code did not enforce. After this audit, treat each such claim as a test case.

---

## 3. Target architecture — "Datapool v2" for multi-report generation

The principle: **reports never query registers directly. They declare what they need from a
semantic layer, and the layer guarantees trust, period, vocabulary and versioning.**

```
 Capture            Verify              Canonical store            Semantic layer             Outputs
 ─────────          ─────────           ───────────────            ──────────────             ───────
 Forms / ORCID  →   Office queue   →    Versioned records    →     Datasets + Metrics   →     ReportTemplate
 Crossref / CSV     (query/verify/      + Period + Vocab           (config rows, like          → ReportRun (async,
 bulk import        reject + evidence)  + Identity/dedup           SAR source_spec)            hashed, audited)
                                        + Provenance                                           → XLSX/PDF/DOCX/JSON
                                                    ↘ Data-quality rules → readiness dashboards
                                                    ↘ Analytics facts (materialized) → BI / dashboards
```

### 3.1 A common record envelope (provenance on every datapool row)

Extend `VerifiedActivity` and apply it to **profile domains too** (Qualification, Experience,
DesignationHistory, Training). Fixes D1 and D4.

```python
class VerifiedActivity(TenantModel):
    status, verified_by, verified_at, verifying_office, verification_note   # existing
    source = CharField(choices=Source)          # SELF | ORCID | CROSSREF | IMPORT | HR | SYSTEM
    source_ref = CharField(blank=True)          # DOI / ORCID put-code / import batch id
    period_start = DateField(null=True)         # real dates, not just year
    period_end = DateField(null=True)
    version = PositiveIntegerField(default=1)
    supersedes = ForeignKey("self", null=True)  # amendment chain
    verified_payload_hash = CharField(max_length=64, blank=True)  # SHA-256 of fields+evidence at verify time
```

Rules:
- **Verified rows are immutable.** This is enforced now via F2. An amendment creates `version+1` in DRAFT with `supersedes=old`. Once that version is verified, the old one becomes `SUPERSEDED`. Add that status.
- At verify time, store `verified_payload_hash` over the business fields plus linked evidence SHA-256s, and write an audit entry with the hash. A locked SAR snapshot then references record ids **and** hashes.

### 3.2 Reporting periods as data (fixes D2)

```python
class ReportingPeriod(TenantModel):
    kind = CharField(choices=[ACADEMIC_YEAR, FISCAL_YEAR, CALENDAR_YEAR, SEMESTER, SAR_CYCLE, CUSTOM])
    code = CharField()            # "FY2024-25", "AY2025-26", "FALL-2025"
    start = DateField(); end = DateField()
```

- Every register gets `period_start`/`period_end`. For publications this is the publication date, and for grants it is the full grant span.
- Keep `year` for backwards compatibility, derived on save from `period_start` when it is missing.
- Datasets filter by **overlap** with the requested period, not by `year=`. Seed FY (Jul–Jun) and AY periods per tenant. `EvaluationCycle` should point at a `ReportingPeriod`.

### 3.3 Controlled vocabularies with crosswalks (fixes D3)

```python
class Vocabulary(Model):      code = "pub_type" | "supervision_level" | "degree_level" | ...
class Term(TenantModel):      vocabulary, code, label, sort, active, tenant=None (global) or override
class TermMapping(Model):     term, target_scheme ("HEC_HES", "CERIF", "PEC", "QS"), target_code
```

- Change free-text fields to validated codes. Store the code in the column and validate it in the serializer against `Term`.
- **Crosswalks** replace `_degree_type()` and similar parsers. HES asks for `degree_level` mapped to `HEC_HES`, and PEC asks for its own scheme from the same data.
- Migrate existing data with a one-off normalisation command that reports any values it cannot map.

### 3.4 Identity and shared records (fixes D5)

- Change `PublicationAuthor` to `(publication, employee nullable, name, position, is_corresponding, affiliation)`, as a `TenantModel`.
- One `Publication` per DOI per tenant. Each internal co-author is a `PublicationAuthor(employee=...)`. Each author's **claim** (for SAR/CV) is a lightweight `AuthorshipClaim` that goes through verification.
- The same pattern applies to grants: `GrantInvestigator(employee, role=PI|CO_PI, share_percent)`.
- **Institutional metrics count distinct works. Personal metrics count claims.** This rule removes the double counting.
- Add global identifiers to `Employee`: ORCID (already present), Scopus and WoS. Validate ORCID with its checksum.

### 3.5 Semantic layer: Datasets and Metrics as config (fixes D6, the key enabler)

Generalize the SAR `source_spec` → `resolve_activity` idea, which is the best design decision in the
codebase, into a reusable registry:

```python
class Dataset(Model):          # "verified_publications", "teaching_load", "faculty_roster"
    code, base_model, default_filters (JSON), trust = VERIFIED_ONLY | INCLUDE_CLAIMED_LABELLED
    grain = "record" | "employee" | "org_unit" | "program"

class Metric(Model):           # "pubs_if_count", "phd_produced", "credit_hours_total", "grant_amount_pkr"
    code, dataset, aggregation (COUNT|SUM|AVG|MAX|DISTINCT), field, filters (JSON, same spec language),
    unit, period_semantics ("overlap" | "end_in" | "start_in")

class ReportTemplate(Model):   # "HES_FACULTY_DETAIL_v2025", "QEC_SAR", "PEC_OBE", "ORIC_KPI"
    code, version, output_kinds, owner_roles, period_kind, regulator, effective_from/to
class ReportSection(Model):    template, sheet/heading, grain, dataset, order
class ReportColumn(Model):     section, header, source ("field:org_unit.name" | "metric:pubs_if_count"
                               | "vocab:degree_level→HEC_HES" | "const:Main Campus" | "expr:..."), required, validation
```

- One engine, `apps/datapool/engine.py`, that does `run(template, tenant, period, scope) → tabular result`. Renderers (XLSX, PDF, DOCX, JSON, CSV) are thin, swappable adapters.
- SAR prefill becomes one consumer of the same `Metric` definitions. Keep SAR's specialised scoring, but feed it from metrics.
- **A new report becomes a set of config rows plus a test, not new Python.** Ship templates as versioned fixtures (`seed_report_templates`). Regulator format changes become a new template version, and old runs stay reproducible.
- Expose `GET /api/v1/datapool/metrics/?metric=...&period=...&group_by=org_unit` for dashboards. Authority dashboards, rankings submissions and the platform-owner analytics all read the same numbers.

### 3.6 Report runs: async, reproducible, audited (fixes D8, S4)

```python
class ReportRun(TenantModel):
    template (+version), period, scope (org filter), requested_by, status (QUEUED|RUNNING|DONE|FAILED),
    params JSON, row_counts JSON, data_snapshot (JSON or file: record ids + verified_payload_hash),
    artifact (private file), artifact_sha256, started_at, finished_at, error
```

- Run it as a Celery task. The UI shows progress and a download history. Downloads go through the same private ACL as evidence.
- Each run writes an audit entry with `artifact_sha256`. "What did we send HEC?" is then one query.
- Consider a "submitted" flag that freezes the run and its snapshot, the same way SAR LOCK does.

### 3.7 Data-quality and readiness engine (fixes D7)

```python
class QualityRule(Model):   code, dataset, severity (BLOCKER|WARN), check (JSON spec: required field,
                            regex, range, cross-field, evidence_required, duplicate_key), message, templates[]
```

- Compute nightly and on save. Store results in `QualityIssue(record, rule, status)`.
- Per-employee **readiness** ("Your data is 82% ready for HES 2025, 3 blockers") on the faculty dashboard.
- Per-report readiness for officers before they export. This moves the current HES `_hes_validation` into config.

### 3.8 Analytics store (optional, Phase 4)

- Postgres materialized views (or dbt models): `dim_employee_period` (SCD-2 from DesignationHistory + org history, fixes D9), `dim_org`, `dim_period`, `fact_publication`, `fact_teaching`, `fact_supervision`, `fact_grant`.
- Refresh them after verification events. This serves dashboards and an optional Metabase/Superset embed per tenant (RLS-aware), and gives cheap cross-tenant benchmarking for the platform owner using aggregated, anonymised data only.

### 3.9 Bulk capture (feeds the pool without burdening faculty)

- An `ImportBatch` model for CSV/XLSX templates per dataset (teaching timetable, enrollment, HR master, legacy SAR years). Validate against `QualityRule` before commit, keep every batch reversible, and set `source=IMPORT, source_ref=batch_id` on every row.
- Expand harvesting: Crossref and ORCID exist today. Add OpenAlex (authors and institutions, free) and Scopus/WoS when the tenant has keys. Harvested rows start as DRAFT with `source=ORCID/CROSSREF`, and faculty confirm them.
- "Clone last semester" for teaching assignments and course files.

---

## 4. Report coverage matrix (current vs. needed)

| Report | Status today | Missing datapool pieces |
|---|---|---|
| SAR 2026 | Implemented, data-driven | Periods (D2), versioned verified hashes in snapshot (D4) |
| Faculty CV ×3 | Implemented | Verified qualifications/experience (D1), vocab labels (D3) |
| HEC HES Faculty Detail | Implemented (hard-coded) | Periods/FY (D2), campus model use, full/part-time field on Employee, crosswalk (D3), passport no., run history (D8) |
| QEC self-assessment | Implemented projection | Student feedback detail, course-file evidence links by type |
| PREE (PSG-2023) | Implemented projection | Graduate outcomes, alumni/employer surveys (D11) |
| RIPE/IPER | Projection | Facilities, finance, research-output distinct counts (D5) |
| TTS dossier | Implemented with rule table | Verified experience (D1), 5-year window via periods (D2) |
| **PEC OBE** | Placeholder | CLO→PLO attainment exists. Needs complex engineering problems, CQI loop closure, PEO surveys |
| **ORIC annual KPI / HEC ORIC report** | Missing | Distinct works (D5), grant amounts in PKR (D10), commercialization stages |
| **University rankings (QS/THE/HEC ranking data)** | Missing | Distinct works, citations (OpenAlex), faculty FTE by period (D9), international faculty/students |
| **Promotion / Selection Board dossier (BPS)** | Partial (TTS only) | Configurable criteria per designation (generalise `TtsEligibilityRule` into a `Metric` threshold set) |
| **Departmental annual report** | Missing | Delivered for free by §3.5 once metrics exist |

Once the semantic layer (§3.5) exists, every "Missing" row becomes a template plus a few metrics.

---

## 5. Phased roadmap

**Phase 0: Trust hardening (now, partly done)**
- [x] F1–F6 fixed with tests.
- [ ] Decide on and run `verify_audit --repair --yes` on existing DBs after a backup.
- [ ] S1 HttpOnly cookies and token blacklist. S2 provisioning gate. S3 subscription enforcement. S4 export audit.
- [ ] Frontend: hide Edit/Delete for CLAIMED/VERIFIED rows. Show the "locked" reason.

**Phase 1: Canonical datapool (2–3 sprints)**
- [ ] Envelope fields plus `SUPERSEDED` status and the amendment flow (§3.1).
- [ ] Verification lifecycle for Qualification, Experience, DesignationHistory and Training (D1).
- [ ] `ReportingPeriod` with seeded FY/AY. Add `period_start/end` to every register, plus a backfill migration (§3.2).
- [ ] `Vocabulary/Term/TermMapping`, plus a normalisation command and serializer validation (§3.3).
- [ ] Acceptance tests: tamper-proof verified rows, period-overlap correctness, vocab rejection.

**Phase 2: Semantic layer and report engine (2–3 sprints)**
- [ ] `Dataset/Metric/ReportTemplate/Section/Column` plus the engine and renderers (§3.5).
- [ ] Port HES first (the strictest format), then QEC, PREE, RIPE and CV onto templates. Golden-file tests compare the old and new workbooks cell by cell.
- [ ] `ReportRun` with Celery, history UI and private downloads (§3.6).
- [ ] SAR prefill reads from `Metric`s. Existing SAR fidelity tests must stay green.

**Phase 3: Quality and capture (2 sprints)**
- [ ] `QualityRule/QualityIssue` and readiness widgets (§3.7).
- [ ] `ImportBatch` for timetable, HR master and enrollment. OpenAlex harvesting (§3.9).
- [ ] Shared publications and grants with authorship claims (§3.4), plus a data migration that merges duplicate DOIs.

**Phase 4: New reports and analytics**
- [ ] PEC OBE, ORIC KPI, rankings data pack, departmental annual report as templates.
- [ ] Materialized analytics views and authority dashboards (§3.8).
- [ ] Playwright E2E covering the `idea.md §28` demo script.

**Definition of done for "datapool ready for multi-report":**
1. No report module imports an `oric`/`people` model directly. They go through `Dataset` only.
2. Every exported cell can be traced to a record id, version, verifier and evidence hash.
3. The same metric (e.g. "PhD produced, FY2024-25, Dept CS") returns the same number in SAR, CV, HES, RIPE and the dashboard.
4. Adding a new regulator report needs no code changes beyond fixtures and tests.

---

## 6. Files changed in this session

- `backend/apps/core/tenancy.py`: tenant resolution now matches cookie authentication (F1)
- `backend/apps/oric/views.py`: locked edit/delete for non-editable statuses, and claimed-only reject (F2, F3)
- `backend/apps/audit/models.py`: correct global chain tip (F4)
- `backend/apps/people/views.py`: masked list serializer for all roles (F5)
- `backend/apps/core/platform_views.py`: impersonation audit entry (F6)
- `backend/apps/core/tests/test_datapool_integrity.py`: 5 regression tests (new)

Verification: `.venv/bin/python manage.py test` → **100 tests OK**. No frontend files changed.
