# UNI-MASS — Feature & Security Dossier

**University Management, Appraisal & Services Suite**
A custom-built digital campus platform: Django 6 + DRF + PostgreSQL + Celery/Redis backend, Next.js 16 frontend, Traefik-fronted Docker stack. Designed for the University of Agriculture Faisalabad (UAF) — digitizing paper workflows end-to-end, starting with the SAR (Self-Assessment Report) appraisal proforma.

---

## 1. What the platform does

UNI-MASS replaces paper-based university administration with a verifiable digital chain:

> **Employee claims account → fills SAR proforma → evidence attached (file/URL) → desk-to-desk authority review (HoD → Dean → VC) → verified marks → locked result → grade + increment decision → permanent audit trail.**

Around that core it adds the daily-work layer: presence/duty tracking, an organizational calendar workspace, notifications, and computed efficiency reports — so an employee's whole working year lives in one system.

---

## 2. Feature catalog

### 2.1 Identity & onboarding
- **Account claim flow** — employee proves identity by P.No + CNIC + official email → OTP challenge → account auto-linked to HR record (no self-registration, no fake accounts). Lockout + resend cooldown + IP capture.
- **JWT auth** (SimpleJWT, throttled token endpoints) · role model `UserRole` (FACULTY/HOD/PRINCIPAL/DEAN/ORIC/VC/REGISTRAR/ADMIN/AUDITOR) with scope.

### 2.2 SAR proforma — the flagship (paper-faithful digital)
- **Exact 2026 proforma digitized**: 7 categories (A Teaching 40 · B Funding 15 · C IP 7 · D Publications 13 · E Activities 5 · F Admin 10 · G Pen Picture 10 = 100), 80 parameters, seeded as a versioned `FormTemplate`.
- **Tab UI** — single-row tab bar (A–G) with letter chip, live `claimed/max` score, gold active state.
- **Sub-section bands** — the paper's own parts: `A1 Teaching (max 25)` / `A2 Supervision (max 15)`, `F1–F4` admin blocks, `G1/G2/G3` pen-picture split (HoD 5 / Dean 3 / VC 2) — each with its cap and proforma rule text.
- **41 per-parameter footnotes** from the official docx, attached to the exact row ("member ≤3", "ISSN article can't re-claim in D", "report essential — via ORIC", "marks to main filer/PI").
- **`wt × no = score` inline** — `4 × 2 = 8.00` computed live per row; matrix-type params (supervisor/co-sup/member) grouped as sub-tables.
- **Live summary sheet** — the proforma's single `A|B|C|D|E|F|G|Grand` row, claimed + verified lines, grade label, increment/appreciation flags.
- **Draft → Prefill → Submit** — ORIC-verified records prefill parameters *without* overwriting typed values (`source = MANUAL|PREFILL`); empty SARs can't submit (server-side guard).
- **Authority skin** — the same form becomes a verification checklist on a reviewer's desk: claimed → verified column, evidence links (📎 file / 🔗 URL) clickable, "Accept all claimed", per-row verify.
- **Evidence** — file upload (10 MB cap, MIME whitelist, sha256 fingerprint) **or external URL** (http/https only, audit-logged); ORIC-scoped access; links validated to owned records only.
- **Dossier PDF** — per-SAR printable record; snapshots frozen at lock.

### 2.3 Workflow engine — config, not code
- `WorkflowDefinition → Stage → RoutingRule` tables drive the chain; `AUTHORITY_OF_FACULTY`/`AUTHORITY_OF_ORG`/`ROLE` resolvers map SARs to the right desk (Math → its own HoD).
- Tasks carry allowed actions, SLA `due_at`, delegation (`on_behalf_of` with loop guard).
- RETURN needs a mandatory reason; resubmit cancels stale tasks (no duplicates); vacant posts fall back to next authority or ADMIN + alert (never a dead task).
- **Skip-self rule** — a post-holder evaluating their own SAR can never self-approve; `save_verified` requires the pending desk task.
- Jurisdiction enforcement everywhere: `?all=1` scoped by role; Dean can't touch another faculty's SAR; reopen/grieve scoped.
- One open grievance per SAR; parallel stages wait for all; relock preserves every snapshot.

### 2.4 ORIC verified registers
- Publications, Research Grants, Projects — `VerifiedActivity` model: only ORIC-marked VERIFIED rows feed SAR prefill and efficiency counts. Rejection reason + status history.

### 2.5 Presence (attendance) + duty clock
- Employee marks **Present** once/day (idempotent, audit-logged); `duty_end = check_in + 8h`.
- **Topbar countdown chip** — live `◷ 7:23:15` on every page; greys to "duty over" after 8h.
- `/attendance` page — today card (check-in, duty end, progress bar, big clock) + 30-day history.

### 2.6 Workspace — the office calendar
- **CalendarEvent** with kinds (Meeting/Class/Deadline/Event/Leave) and **govt scopes**: Personal → Department → Faculty → University. Dept/faculty scope auto-binds to the creator's org; University is authority-only. Attendees see invites on their own calendar (M2M).
- **Unified agenda** — one feed merges events + pending desk-task due dates + SAR cycle deadlines + presence marks.
- **3-tab UI**: Calendar (month grid, kind-colored dots, day agenda, add-event form) · **My Day** (timeline of any date) · **Meetings** (90-day scoped table with organizer).

### 2.7 Efficiency report (`/reports`)
- **Computed, not claimed**: presence days, desk tasks acted + on-time % (SLA compliance), SAR history per cycle (claimed/verified/grade), ORIC verified counts. The yearly transparency line writes itself.

### 2.8 Notifications
- Bell feed + unread count + mark-read/all; Celery email channel respecting per-user `NotificationPreference`, rendered via `EmailTemplate`. Fires on task-arrival, SAR status changes, ORIC verdicts, SLA breaches.

### 2.9 Shell & UX
- Collapsible **left sidenav** (224px/66px, gold fold-pill, persists), brand header, card hover-glow (theme-aware), dark/light themes ported from `uaf_portal.css` tokens, gold accent system.

---

## 3. Security — how UNI-MASS meets the CIA triad

### 3.1 Confidentiality

| Mechanism | Where |
|---|---|
| Claim-based onboarding — no public signup | `accounts/claim/*`, OTP + CNIC match |
| Jurisdiction-scoped reads — HoD sees own dept, Dean own faculty, faculty own only | `sar/views.py`, `scoped_events`, ORIC file ACL |
| ORIC file access limited to SARs on their desk | `evidence` ACL |
| Evidence whitelist — can't link files to others' records | `evidence/views.py` link validation |
| PII masking in list serializers (CNIC/NTN/bank) | `people/serializers.py` |
| Pen picture hidden from subject; `save_verified` desk-gated | `sar/views.py` |
| PII view logging — who opened whose record is itself audited | `people` views |
| Private media only — no public `/media/` | evidence download endpoint |
| Rate-limited auth endpoints; account lockout on OTP attempts | throttling, `attempts` field |

### 3.2 Integrity — the part that makes the rating unchallengeable

1. **Append-only hash-chained `AuditEntry`** — every decisive action chained `prev_hash → hash`; `verify_audit` detects breaks; `--repair` needs `--yes` and logs *itself*.
2. **sha256 evidence fingerprinting** — file content hashed at upload; verified value stores `{file_id|url, label, sha256}`.
3. **Frozen snapshot at LOCKED** — the exact evaluated JSON is immutable; relock keeps all versions.
4. **Claimed vs Verified separation** — authorities never overwrite claims; they write a parallel column. Every mark traces to a named verifier + timestamp + audit id.
5. **Template versioning + upsert seeding** — rules-as-data (`FormParameter.rule`, GradeBand, IncrementRule); template edits can't silently rewrite live data (PROTECT FK + update-in-place).
6. **Write gates** — edit only in DRAFT/RETURNED/REOPENED; server-side `400` regardless of UI; empty/0-score submit blocked; verified writes need the pending task.
7. **Jurisdiction + ownership checks on every mutation** — reopen, grieve, evidence link, ORIC verdict, event scope, event delete.
8. **Workflow task invariants** — cancel-siblings on parallel completion, resubmit dedup, delegation loop guard, vacant-post fallback, skip-self.
9. **Upload gates** — size cap + MIME whitelist (storage-integrity).
10. **External-link evidence** — typed http/https, audit-logged.
11. **Anti-duplicate claims** (planned §6.2) + **Result Certificate** (planned §6.3): RSA-signed result digest + QR verify endpoint + off-system digest emails + `prove_result` re-scoring + DB-level `REVOKE UPDATE/DELETE` — the stack that takes integrity from "enforced in code" to "provable to a committee".
12. **Per-employee RSA e-sign** (planned §6.4): encrypted private key on profile, signature stamped on every decisive action + visual signature on dossier.

### 3.3 Availability

- Postgres + Redis + Celery worker + web/api split — horizontal scale path; API on :8000 inside compose, web proxy :3000.
- Pagination everywhere (`page_size`), `select_related`/`prefetch` on hot paths, upsert seeds that never crash on live data.
- SLA + escalation fields on tasks (`due_at`, `escalated_at`) → reminders/breach notifications keep work moving instead of silently stalling.
- `verify_audit` health job; Traefik TLS front; `.env`-isolated secrets; retention jobs planned for audit/notification growth.

---

## 4. What the demo shows today

```
fac1@demo.edu  → /sar: paper header, A–G tabs, A1/A2 bands, footnotes,
                 wt×no=score, 📎/🔗 evidence, save → prefill → submit
               → /attendance: Mark Present → topbar ◷ 7:59:5x countdown
               → /workspace: Calendar + My Day + Meetings; dept-scoped event
               → /reports: presence, desk SLA, SAR history, ORIC counts
hod@demo.edu   → /pending: SAR on desk → verified column → VERIFY/RETURN
dean/vc        → same chain; LOCKED → grade + increment flags
oric@demo.edu  → verify/reject register entries → prefills SAR
```

**Backend suite: 61+ tests green** (claim/OTP, attendance, workflow dedup, jurisdiction, evidence ACL, prefill merge, empty-submit guard, workspace scoping, agenda, audit fixes).

---

## 5. Against MASTER_PLAN — where we stand

- **Done**: full audit-fix program (12 bugs), paper-faithful SAR (tabs/bands/footnotes), URL evidence, presence + duty clock, workspace suite, efficiency report, sidenav shell, scope rules.
- **Next per plan**: scoped employee search + dossier (§6.5), Result Certificate + QR (§6.3), per-employee e-sign (§6.4), push notifications, bulk authority actions, retention jobs, HR cycle screen, JWT rotation.
- **Deferred to sellable phase**: tenant config, branding, SIS overlap dedupe.
