# UNI-MASS — Project Status

> Living document. Last updated: 2026-11-20 · commit `a2e1073`
> Goal: a sellable, paperless university management platform — pilot at own
> university first, then license to others. Source of truth for scope:
> `PLAN_V2_CUSTOM.md` (phases §14, security §15, open questions §18).

---

## 1. Stack

| Layer | Tech | Notes |
|---|---|---|
| Backend | Django 6.x + DRF + SimpleJWT | `backend/` · 11 apps · 62 models · 624 URL patterns |
| Frontend | Next.js 16 + React 19 + TS | `frontend/` · App Router · uaf_suite design system ported 1:1 (dark/light/auto) |
| DB | PostgreSQL (prod) / SQLite (dev) | `DATABASE_URL` env |
| Jobs | Celery + Redis (configured) | beat: hourly `escalate_overdue_task`; `send_notification_email` task; worker runs `-B` in compose |
| Storage | S3-compatible (MinIO in compose) / filesystem | `AWS_S3_ENDPOINT_URL` set → `storages.s3`; MinIO auto-provisions `unimass-evidence` bucket |
| Docs | drf-spectacular | `/api/docs/` · `/api/schema/` |
| PDF | WeasyPrint 70 | SAR dossier |

## 2. What's DONE — verified end-to-end

### Identity & accounts
- JWT auth (header + `unimass_access` cookie fallback), 30-min access / 7-day refresh
- Claim-based signup: P.No + CNIC match → OTP (6-digit, 10-min TTL) → set password → user linked to employee
- **SMTP-ready**: `EMAIL_*` env vars drive real delivery; console backend in dev
- **Hardened**: 60s resend cooldown · lockout after `CLAIM_MAX_ATTEMPTS=5` · attempts audited
- **Rate limiting**: 10/min on token+refresh, 10/hour on claim (verified 429s)
- Argon2id password hashing

### Organization & roles
- Campus → Faculty → OrgUnit (dept/institute/centre/college/sub-campus/office), constituent flag
- Posts + AuthorityAssignment (one live holder per post, officiating flag)
- Roles: FACULTY/HOD/PRINCIPAL/DEAN/ORIC/VC/REGISTRAR/ADMIN/AUDITOR/GRIEVANCE/LAB_CLIENT with scopes SELF→UNIVERSITY
- Delegation model — **now enforced** (see workflow)

### Employee profile
- Salary-slip-derived fields (P.No, designation, appointment type, BPS, CNIC/NTN/VPF/ECR, bank, service dates) + computed length-of-service
- Child tables: qualifications, experience, designation history, trainings, admin assignments
- **Real completeness %** (5 core fields + ≥1 qualification + ≥1 experience) — SAR submit blocked until 100%
- Self-edit: `cell`, `personal_email` only. Master fields → **ProfileChangeRequest** → HR/Registrar decide → applies value + notifies
- Sensitive-field masking (CNIC/bank hidden from non-owners); **PII access logging** on cross-record views
- Profile page: 6-step wizard, real %, row add/remove, change-request panel

### Workflow engine (the heart)
- Versioned definitions, stages (key/label/order/resolver/allowed_actions/SLA/status_hint), routing matrix by faculty/designation/appointment-type/post-held
- Resolvers: AUTHORITY_OF_ORG · AUTHORITY_OF_FACULTY · ROLE · FIXED_USER · SUPERIOR_OF_PREVIOUS
- Actions: VERIFY/APPROVE/SCORE/RETURN(reason-required)/FORWARD/REJECT/COMMENT; hash-stamped `WorkflowAction` records
- My Pending inbox (subject name, SAR link, due date, stage-allowed actions only)
- **Status hints** mirror stage onto subject (SUBMITTED→HOD_REVIEW→DEAN_REVIEW→VC_REVIEW→LOCKED; RETURN→RETURNED; REJECT→DISQUALIFIED)
- **Delegation**: active Delegation reroutes task to delegate, `on_behalf_of` stamped on task + audit
- **Escalation**: `escalate_overdue()` — SLA breach → notify assignee + next-stage authority (or ADMIN), idempotent, `escalated_at` stamped

### SAR 2026 (flagship) — Science-faculties proforma
- **80 parameters** across A–G encoded from the real proforma: weights, caps, roles, Math&Stat variant (B:10/E:10), constituent-college G1 split, TTS year-1/2, FYP extended cap, claimed_in_a2 double-claim guard — all config
- 12 grade bands + 12 increment rules (BPS 50/55/60/65 · TTS 60/70/75/80 · appreciation ≥80/85 · extra ≥90/95 · **G≥5 mandatory gate**)
- Scoring engine: weight×count, ratio formula (credit-hours ÷ approved × 18), money-per-million rows, section caps, claimed/verified totals
- **Prefill** from VERIFIED ORIC records only
- Flow: draft → submit → HoD verify+G1 → Dean verify+G2 → VC approve+G3 → **LOCKED** (auto-snapshot)
- **Snapshot**: frozen JSON + SHA-256 at lock; **PDF dossier** (official proforma layout: header, scores, evidence, actions, snapshot time)
- **Deadlines**: per-stage `CycleDeadline`, blocks act/submit past due unless `allow_late`
- **Reopen**: owner requests w/ reason → Dean/VC/Registrar/Grievance/Admin decide → `REOPENED` (resubmittable)
- **Grievance**: owner files → authority decides → outcome recorded + notified
- **Disqualification**: REJECT action → DISQUALIFIED + reason
- **Performance track**: `SARPerformanceYear` written on lock + legacy import support; 5-year trend shown on SAR page
- Authority review UI: verified-score inputs, pen-picture (confidential), evidence attach, stage action buttons

### ORIC
- All 12 registers (publications, grants, projects, patents, startups, awards, supervisions, outreach, consultancy, technologies, linkages, invention disclosures) — one viewset shape, `build_serializer` factory
- Status machine DRAFT→CLAIMED→VERIFIED/REJECTED; only VERIFIED feeds SAR/KPIs
- Scoped: faculty own rows; ORIC sees all + verifies (reason mandatory on reject)
- **CSV export** per register (`/oric/<reg>/export`)

### Evidence
- Multipart upload → `EvidenceFile` + `EvidenceVersion` with **SHA-256 + prev_hash chain**
- Generic links to any record (SAR parameters wired); private ACL (owner, pending-task authority, ORIC/staff) — unrelated faculty gets 404
- SAR page: per-parameter attach + downloadable chips

### Audit & notifications
- **Hash-chained `AuditEntry`** (prev_hash → GENESIS) on every state change: SAR submit, pen picture, evidence upload, workflow act, ORIC actions, claim rejections, employee views, change requests
- Notifications: TASK_OPENED · PROGRESS · RETURNED · REJECTED · COMPLETED · ORIC_VERIFIED/REJECTED · SLA_BREACH · PROFILE_CHANGE
- Topbar bell: unread badge, dropdown, mark-read/all, deep links

### Dashboards (per role)
Faculty (own SAR/scores/ORIC counts) · HoD (dept desk) · Dean (faculty scope) · VC (university pipeline) · ORIC (register queues) · Admin (system-wide) — all role+scope aware, verified for all 10 accounts

### Exports/reports (basics)
- `/sar/sars/export` — authority-only CSV: per-SAR claimed/verified/pen/grade/increment/appreciation/extra + dates
- ORIC per-register CSV export

### Testing
- **38 tests, all passing**: 9 engine fixtures + 11 workflow-flow (incl. parallel stages, delegation, escalation, deadlines) + 8 SAR-API (scoping, gates, acted-access, N+1) + 8 people-security + 5 claim-flow (run: `manage.py test apps`)

---

## 3. Bugs found & fixed this project

| Bug | Fix |
|---|---|
| Next rewrite stripped trailing slash → Django POST 404s | `ApiSlashMiddleware` repairs internally; `APPEND_SLASH=False` |
| Proxy↔Next 308 ping-pong (ERR_TOO_MANY_REDIRECTS) | `skipTrailingSlashRedirect` + canonical slashless URLs |
| Browser-cached 308 vs flipped config = infinite loop | serve both forms with 200 — cache-proof |
| Dean tasks resolved to `assignee=NULL` (dead end) | Dean post under faculty office; VC→ROLE strategy |
| SAR status never advanced through stages | `status_hint` on stages syncs subject status |
| REOPENED/RETURNED SARs couldn't resubmit | submit accepts DRAFT/RETURNED/REOPENED |
| **Any user could PATCH any employee's CNIC/bank** | non-staff writes → 403; master fields via HR change-request |
| `EmployeePublicSerializer` broken (fields+exclude) — masking never worked | explicit field list |
| Evidence download denied to legitimate HoD | fetch by id then ACL check |
| `save_verified` used claimed grand total | per-parameter verified + capped section sum |
| `weasyprint` missing from requirements | added (Docker builds would have broken) |
| OT P/claim unbounded | cooldown + lockout + throttles |
| CSRF — cookie JWT accepted on writes | cookie = read-only fallback; writes need Bearer header |
| Blank master CNIC → claimable by anyone | reject; same message as no-match (no oracle) |
| REJECT/disqualify without reason | comment now mandatory; writes `disqualified` + reason |
| Authorities lost SAR access after acting | queryset includes SARs with tasks I acted on |
| SAR list N+1 (breakdown per row) | breakdown computed on detail only |
| Claim email/username collision → 500 | friendly 409 before create |
| Pen picture writeable by anyone with view access | pending-desk-holder only + stage→G key gate |
| `is_parallel` stages ignored | all-assignee tasks; advance waits for last actor; RETURN/REJECT cancels siblings |
| Evidence-required params unchecked at submit | submit blocked until required links attached |
| Unordered pagination (3 viewsets) | explicit `order_by` |
| AuditEntry hash computed before `created_at` was populated → every entry hashed `ts:""`, chain unverifiable | `created_at` pinned via `default=timezone.now`; chain re-verified after `--repair` |
| Empty-but-set `DATABASE_URL` parsed as configured → `ImproperlyConfigured` | explicit SQLite fallback guard |
| Notification email fallback (no broker) bypassed `EmailTemplate` | fallback now runs the same task body |
| Mapped-office verifier got 404 on register rows | `get_queryset` includes the `VerificationOfficeMap` office, not just ORIC |
| MinIO healthcheck used `mc` (not in server image) | `curl /minio/health/live` |
| api container never ran migrations on fresh Postgres | compose `command` migrates then serves |
| Tests depended on live Redis when `.env` present | locmem cache + `CELERY_TASK_ALWAYS_EAGER` under `test` |

---

## 4. What's REMAINING

### Must-do for a credible demo (sellable milestone = end of Phase 4/5)
1. **Docker end-to-end** — compose validated (`config` clean, 7 services, MinIO + migrate-on-boot); **live `docker compose up` not run — Docker daemon unreachable from this WSL session** (needs Docker Desktop WSL integration enabled, or run from Windows)
2. **CI** — GitHub Action: ruff + `manage.py test` + `npm run build` (Phase 0 exit criterion, still open)
3. ~~MinIO/private object storage~~ — **done**: `minio` + `minio-init` (auto-creates `unimass-evidence` bucket) in compose; `storages.backends.s3.S3Storage` engaged when `AWS_S3_ENDPOINT_URL` set, filesystem fallback otherwise
4. **Real 2FA** — `totp_secret`/`pyotp` present but no enroll/verify flow
5. ~~Employee bulk import~~ — **done**: `manage.py import_employees csv` (upsert, dry-run verified: 2 created / 1 updated / 0 errors)
6. ~~Celery wiring~~ — **done**: `escalate_overdue_task` + `send_notification_email` tasks; beat schedule hourly; worker runs `-B` in compose
7. **Full reports pack** — plan says 10–15 reports; only 2 CSV exports exist (add: dept SAR completion, authority turnaround/SLA, ORIC by faculty/year, increment-eligibility list, evidence audit trail)

### Production hardening (Phase 7)
- Security review: CSP headers, field-level encryption for CNIC/bank (currently plaintext + comment), Argon2 ✅ done, TLS termination, least-privilege DB role
- Backups: daily encrypted + restore drill
- Load test + accessibility (WCAG AA) audit
- Monitoring/logging stack
- i18n/Urdu UI (planned, not started)

### Packaging (Phase 8)
- Installer/deploy runbook, per-university config + white-label (`BRAND_NAME` env exists), upgrade scripts, demo dataset generator

### Later phases
- Lab module (models not started — `LAB_CLIENT` role reserved)
- ERP-lite (finance/procurement/inventory) — by demand
- Arts/Humanities/Social-Sciences proforma — **needs the source document**
- `SUPERIOR_OF_PREVIOUS` resolver unused in seeded chains

---

## 5. What could be IMPROVED

| Area | Improvement | Why |
|---|---|---|
| Auth | Refresh-token rotation + blacklist on logout | `BLACKLIST_AFTER_ROTATION=False` today |
| Audit | ~~`verify_audit_chain`~~ **done** — `manage.py verify_audit [--repair]` | prove chain integrity on demand |
| SAR engine | Property-based tests (random claim sets) | stronger than 9 fixtures |
| Scoring | Cache `breakdown` on SAR row | recomputed per request now |
| Frontend | SAR table virtualization (80 rows × inputs) | fine now, heavy at scale |
| Workflow | `is_parallel` stages honored (all-must-act) | field exists, engine serializes |
| ORIC | Bulk verify + office-map routing | officer throughput |
| Evidence | Virus scan hook + MinIO presigned URLs | prod-grade private files |
| API | ETag/caching on dashboard | it aggregates per request |
| UX | Draft autosave indicator + resume | faculty abandonment risk |
| Ops | `run_escalations` on Celery beat + Sentry | unattended ops |
| Demo | `seed_realistic` dataset (3 faculties, 50 SARs) | better sales demo |

---

## 6. Open questions — need answers from you (plan §18)

1. **Why was the previous tender rejected?** Everything should answer that.
2. Arts/Humanities/Social-Sciences proforma — provide the document.
3. Verify merged cells in the grade-band table (I assumed ≤40 / 70–79) + VPF/ECR meaning.
4. Product name/logo final? Urdu UI in v1?
5. Pilot: UAF-specific first or generic multi-university template?
6. Hosting: on-prem per university, or you host?
7. Real SMTP provider credentials for OTP (currently console).

---

## 7. Run it

```bash
# backend  :8001
cd backend && .venv/bin/python manage.py migrate && \
  .venv/bin/python manage.py seed_demo && .venv/bin/python manage.py runserver 8001
# frontend :3000
cd frontend && npm run dev
# tests
cd backend && .venv/bin/python manage.py test apps     # 32 tests
# SLA sweep (cron/celery-beat)
cd backend && .venv/bin/python manage.py escalate
```

**Logins** (all `demo1234`; admin `admin123`):
`fac1–fac4@demo.edu` · `hod@` `hod2@` `dean@` `vc@` `oric@demo.edu` · `admin@demo.edu`

**Known demo shortcuts:** OTP prints to console; evidence on local disk; SQLite dev DB; fabricated demo data only.
