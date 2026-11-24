# UNI-MASS — Master Plan (tender context, decisions, roadmap)

_Last updated: 2026-11-24 · status: Phase-1 (SAR) functional demo on Docker_

---

## 1. The real brief

You won the tender to **digitalize the university's entire paper workflow**.
After this project, everything goes through this app.

- **Hierarchy:** Faculty → HoD → Dean → ORIC → VC (plus Registrar/HR admin)
- **Scale:** ~50+ departments, 9 faculties, 12 institutes, 3 constituent
  colleges (UAF: ~686 faculty, ~3000 admin staff, 32,500 students)
- **Everyone:** signup/signin, full employee profile, role-based access
- **Profiles are write-once** (govt records): non-editable after creation;
  any change goes through the upper hierarchy as a formal request
  (*implemented* — `ProfileChangeRequest` → HR approve/reject → applies + audit)
- **Phase 1 = SAR** (annual appraisal) — must be **easy to understand, easy
  to fill**

## 2. What's already built (verified working)

| Requirement from the brief | Built | How |
|---|---|---|
| Signup/signin for everyone | ✅ | Claim flow: P.No + CNIC + official email → OTP → account. JWT login, argon2, rate-limited, lockout |
| Full employee profile | ✅ | Master record + quals/experience/training/designation-history/bank; completeness % gates SAR |
| Non-editable profile + hierarchy changes | ✅ | Master fields HR-only; user files `ProfileChangeRequest` → HR approves → applied + audit + notify |
| Fac→HoD→Dean→ORIC→VC workflow | ✅ | Versioned workflow engine: stages, resolvers, dept-scoped routing, parallel stages, deadlines, SLA escalation, delegation |
| 50+ departments | ✅ | Org tree (Faculty→OrgUnit→Post→AuthorityAssignment); tasks route per-department — fac4's SAR goes to hod2, not hod |
| SAR 2026 proforma | ✅ | All 80 parameters, weight×number engine, caps, grade bands (cadre-aware), increment/appreciation thresholds, G1/G2/G3 pen pictures |
| Evidence (paperless) | ✅ | Upload + sha256 chain + ACL'd downloads; required-evidence gate |
| Verification stages | ✅ | Per-stage verified scores, pen pictures, return/reject with mandatory reason, disqualification tracking |
| Lock + official output | ✅ | WeasyPrint dossier PDF (paper layout), frozen snapshot, 5-yr performance track |
| Exceptions | ✅ | Reopen + grievance flows with decisions + notifications |
| Audit | ✅ | Append-only hash-chained log + `verify_audit` command |
| Notifications | ✅ | In-app bell + email via `EmailTemplate` + prefs |
| Infra | ✅ | Docker stack (Postgres+Redis+api+worker+web), Celery beat, S3-ready, exports |

## 3. Research: what UAF/others already do

- **UAF today:** SIS portal, LMS, "Staff Login", ORIC site exist — but SAR
  is still a Word proforma emailed as soft copy, HoD prints a 7-page hard
  copy to verify. **Our app replaces exactly this gap** — the doc itself
  mandates online submission by Jan 10.
- **NUST "Qalam":** profile + research portal + appraisal reports in one
  faculty dashboard, role menus — same architecture as ours.
- **BNU:** dedicated `pms.bnu.edu.pk` Faculty Appraisal System; their form
  lets the Dean **modify** the faculty's evaluation — confirms the
  reviewer-edits-claimed pattern we implemented.
- **UAJK + most public unis:** still distributing Word proformas — the
  common pattern we're replacing.

**Takeaway:** nobody in this space redesigned the *form* — winners digitalized
the **paper 1:1 and killed the paper around it** (routing, verification,
evidence, lock, archive).

## 4. THE decision: how to fix the SAR form

Your confusion: uni says "SAR will be manual for type or edit" — do we keep
the real form design or rebuild it?

### Answer: **replicate the paper form faithfully on screen — keep the form, digitize the paper**

Why this is right:

1. **They asked for it.** "Manual for type or edit" = faculty types values
   like on paper — free entry, not a wizard that re-interprets their form.
   The paper IS the legal proforma; any redesign invites "this isn't our
   form" objections at demo.
2. **Every faculty member already knows the paper.** Zero training = the
   biggest adoption factor for a ~700-person rollout.
3. **The audit/dossier must match anyway.** The PDF we generate is the
   official layout — if the screen matches the print, verification is
   instant.
4. **Digital value lives around the form, not in it:** routing, deadlines,
   verified-score columns, evidence attach, lock/snapshot, grievance —
   the paper can't do those; that's where we win.

### What "manual" does NOT forbid (keep these — they're pure wins)

- `wt × number = score` **computed for them** (paper does the same math
  visually — showing `4 × 2 = 8` is replication, not automation)
- **ORIC prefill as suggestions** — verified records pre-fill counts;
  faculty can still edit/override before submit. It's an assist, not a lock.
- Evidence attach per row (replaces stapled photocopies)

### The actual problem with today's `/sar` page

It presents the 80 parameters as a **flat technical table** — the paper's
structure (summary row, sub-tables, role×weight matrices) is lost. That's
why it feels confusing — not because "structured vs manual".

## 5. SAR page redesign spec (paper-faithful, easy)

**Layout = the 7-page proforma, screen-native:**

```
┌─ Header card (auto from profile — exactly like form header) ──┐
│ Name · Designation · BPS/TTS · Dept · Period · Year-in-rank   │
└───────────────────────────────────────────────────────────────┘
┌─ Summary sheet (paper page 1) — live as you type ─────────────┐
│        A     B     C     D     E     F     G    GRAND         │
│ claim 4.0  12.5   0    3.5   1.0   0    —      21.0 / 100     │
│ verified — — — — — — —  (Dean's row, appears at his stage)    │
└───────────────────────────────────────────────────────────────┘
┌─ Category accordion (A → G, one open at a time) ──────────────┐
│  A2 · PhD theses produced          wt   no.    score          │
│       Supervisor                   4   [ 2 ]    8.0           │
│       Co-Supervisor                3   [ _ ]    —             │
│       Member                       1   [ 1 ]    1.0           │
│  rows with claims shown; empty params under "show all" toggle │
│  evidence = paperclip on the row → attach drawer              │
└───────────────────────────────────────────────────────────────┘
┌─ Sticky footer ───────────────────────────────────────────────┐
│ Grand: 21.0/100   [Save draft]   [Submit to HoD]              │
└───────────────────────────────────────────────────────────────┘
```

**Authority view (HoD/Dean/VC) — same page, different skin:**
- Claimed rows as a **checklist**: `claimed 8.0 → [verified __]` with
  "Accept all" button; blank claims hidden
- Pen picture as a panel (not buried in a tab)
- The summary sheet shows their verified row filling up
- Verify/Return/Reject + mandatory reason inline

**Backend: zero changes needed** — the API already returns sections,
subtotals, verified scores, prefills. This is a `sar/page.tsx` rewrite +
small serializer tweaks (group key for sub-tables).

## 6. Roadmap — the sellable product

### Phase 1 — SAR pilot (NOW — the tender deliverable)
| # | Task | Status |
|---|---|---|
| 1 | `/sar` paper-faithful redesign (§5) | **next** |
| 2 | Real employee import (HR CSV of ~686 records) | ✅ cmd exists — needs their real file |
| 3 | Real SMTP for OTP (their mail server creds) | config only |
| 4 | UAT with 1 department (e.g. Agronomy, ~20 faculty) | needs their nod |
| 5 | Dossier PDF = exact paper print (7-pager, signatures row) | partially done |
| 6 | Constituent-college split (G1: 2 chair + 3 principal) | model supports; needs seed config |

### Phase 2 — Institution-wide workflow
- Role screens for Registrar/HR (today Django admin is the stopgap)
- Reports pack: dept SAR completion, authority turnaround, increment list,
  ORIC by faculty/year (2/15 exports exist)
- Minutes/agenda, leave, other paper forms → same form-engine (the
  proforma template system already generalizes)

### Phase 3 — Sellable product
- Per-university config (org tree, templates, branding, SMTP) — already
  config-driven by design
- Installer + runbook, backup/restore drill
- Hardening: field encryption (CNIC/bank), CSP, load test, a11y
- Arts/Hum/SS proforma (**still needs the document**)

## 7. Risks / things only you can supply

1. **Real employee master data** (P.No, CNIC, email, dept, designation) —
   `import_employees` is ready; we need their HR export
2. **SMTP credentials** — OTP emails currently print to console
3. **Arts/Hum/SS proforma document**
4. **Naming**: "UNI-MASS" is a working title — product name/logo/branding
5. **Their current SAR portal** — does SIS already have a SAR module we're
   replacing? Worth asking before the demo
6. **Grade-band merged cells** (Assoc/Prof ≤40, 70–79 — confirm my reading)
7. **Where it runs** — on-prem server vs hosted; affects install/backup plan

## 8. My recommended next moves (in order)

1. **Rebuild `/sar` as the paper-faithful form (§5)** — biggest perceived-value
   win; it's what they'll judge in the demo
2. **Get 1 real department's data** + import → real UAT
3. **Dossier pixel-match to the paper 7-pager** (signature rows, tick boxes)
4. **Show them the audit + evidence chain** — that's the "can't do on paper"
   moment that sells digitalization
5. Lock down Phase-1 scope, then Phase-2 forms via the template engine
