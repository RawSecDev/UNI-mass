# UNI-MASS — Test Flow

End-to-end test script for the whole platform. Run the stack, log in as each
role, follow the numbered flows in order.

## 0. Start the stack

```bash
cd ~/CascadeProjects/UNI-mass
docker compose up -d
# wait ~30s, then check:  docker compose ps   (api/web/worker/postgres/redis)
```

| Surface | URL |
|---|---|
| **App** | http://localhost:3000 |
| API (direct) | http://localhost:8001/api/v1/ |
| Swagger docs | http://localhost:8001/api/docs/ |
| Django admin | http://localhost:8001/admin/ |
| Health | http://localhost:8001/health/ |

## 1. Test users

Password for every `@demo.edu` account: **`demo1234`**

| Login | Name | Role | Department / Scope | Use this account to test |
|---|---|---|---|---|
| `admin` | admin | Superuser | whole system | Django admin, grievance decisions, everything |
| `fac1@demo.edu` | Demo Faculty 1 | Faculty — Asst Professor | Agronomy | Profile wizard, SAR draft/submit, evidence, ORIC claims |
| `fac2@demo.edu` | Amina Raza | Faculty — Lecturer | Agronomy | **Locked SAR** — dossier PDF, reopen/grievance buttons |
| `fac3@demo.edu` | Bilal Khan | Faculty — Assoc Professor | Agronomy | **Delegation** — acts for hod, "for Demo HoD" badge |
| `fac4@demo.edu` | Sara Ahmed | Faculty — Asst Professor | **Mathematics** | Dept-scoped routing — her SAR goes to `hod2` |
| `hod@demo.edu` | Demo HoD | Head of Department | Agronomy | HoD verification desk, G1 pen picture, SLA |
| `hod2@demo.edu` | Demo HoD 2 | Head of Department | Mathematics | Multi-dept scoping proof |
| `dean@demo.edu` | Demo Dean | Dean | Faculty of Agriculture | Second-level verification, G2, reopen decisions |
| `vc@demo.edu` | Demo VC | Vice Chancellor | University-wide | Final approve → LOCKED, G3, pipeline dashboard |
| `oric@demo.edu` | Demo ORIC | ORIC officer | ORIC office | Research-register verification, ORIC dashboard |

## 2. The full SAR lifecycle (main flow)

The 2026 appraisal chain: **Faculty → HoD → Dean → VC → LOCKED**

1. **`fac1@demo.edu`** → `/profile`
   - Confirm profile = **100%** (submit gate blocks below that)
   - Try editing a locked field (CNIC/bank) → goes to **Change Request** queue
2. **`fac1`** → `/sar` → **2026 SAR-2026**
   - Fill claimed marks in a few parameters (autosave)
   - On any evidence-required row → **Attach** → upload a file (PDF/image)
   - **Submit** → status `SUBMITTED`, SAR leaves your desk
3. **`hod@demo.edu`** → `/pending`
   - SAR row with **fac1's name** → **Review**
   - Enter *verified* marks + **G1 pen picture** → **Verify** → moves to Dean
   - Also try **Return** on a second SAR (needs a reason) → goes back to faculty
4. **`dean@demo.edu`** → same → verified marks + **G2** → **Verify**
5. **`vc@demo.edu`** → verified marks + **G3** → **Approve** → status `LOCKED`
   - Snapshot + `SARPerformanceYear` row written automatically
6. **`fac1`** → `/sar` → **Download dossier (PDF)** — official proforma with all
   sections, pen pictures, outcome (grade/increment flags)

**Negative checks along the way:**
- fac2 opens fac1's SAR id → **403/404** (ownership)
- fac1 tries `/pen_picture` on own SAR → **403** (authority-only)
- HoD verifies without comment on **Reject** → **400** (reason mandatory)

## 3. ORIC register flow

1. **`fac1`** → `/oric` → pick a register (e.g. *Publications*) → **New record**
   → fill → **Submit** → status `CLAIMED`
2. **`oric@demo.edu`** → `/oric` → **Verify** (or Reject with reason)
   - VERIFIED records feed SAR prefill on the next cycle
   - Faculty gets a bell notification + email (console backend in dev)
3. **Office-map routing** (admin only): Django admin → `VerificationOfficeMap`
   → point `industrylinkage` at `DEAN` → now **Dean** verifies that register and
   ORIC gets 403. Reset to `ORIC` when done.

## 4. Delegation flow

1. **`admin`** → `/admin/` → `Delegations` → active row already seeded:
   `hod → fac3` (Bilal Khan)
2. **`fac3@demo.edu`** → `/pending` → sees hod's task with **"for Demo HoD"** badge
3. Open it → act (Verify) → audit records *fac3 acted on behalf of hod*
4. Deactivate the delegation in admin → task disappears from fac3's inbox
   (stays on hod's)

## 5. SLA & escalation

- Tasks carry `due_at`; overdue → `manage.py escalate` (also runs hourly on
  Celery beat in the worker) → `SLA_BREACH` notification to assignee + the
  escalation target
- Quick test: admin → set a task's `due_at` to yesterday → `docker compose
  exec api python manage.py escalate` → check bell

## 6. Notifications

- Bell icon top-right: unread count, dropdown, deep-links (`/sar?id=…`)
- Fires on: task opened (assignee), progress/return/reject/complete (owner),
  ORIC verified/rejected (faculty)
- `NotificationPreference` toggles email; `EmailTemplate` (admin) customizes
  subject/body per kind

## 7. Profile change-request (HR review)

1. **`fac1`** → `/profile` → edit a protected field → **request change**
2. **`admin`** (or HR role) → change-requests queue → **Approve**
   → value applied + faculty notified (or Reject → notified with reason)

## 8. Claim flow (new account signup)

1. `/claim` → enter P.No + CNIC + official email of a seeded-but-unclaimed
   employee → OTP **printed in api logs** (console backend):
   `docker compose logs api | grep -i otp`
2. Verify OTP → set password → account created, linked to the employee record
3. Wrong code ×5 → **locked (429)**; resend within 60s → **429**

## 9. Audit & integrity

```bash
docker compose exec api python manage.py verify_audit
# → "Chain intact — N entries verified"
```
Every submit/verify/approve/evidence-upload writes a hash-chained
`AuditEntry` (`/admin/` → Audit → read-only).

## 10. Exports

- `/api/v1/sar/sars/export` (authority accounts) — CSV: grade/increment/outcome
- `/api/v1/oric/<register>/export` — per-register CSV for verifiers
- `/api/v1/sar/sars/<id>/dossier` — official PDF

## Reset

```bash
docker compose exec api python manage.py seed_demo   # idempotent re-seed
docker compose down -v                               # wipe DB volume entirely
```
