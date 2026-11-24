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
│  evidence = paperclip on the row → attach drawer (file OR url)│
└───────────────────────────────────────────────────────────────┘
┌─ Sticky footer ───────────────────────────────────────────────┐
│ Grand: 21.0/100   [Save draft]   [Submit to HoD]              │
└───────────────────────────────────────────────────────────────┘
```

**Authority view (HoD/Dean/VC) — same page, different skin:**
- Claimed rows as a **verification checklist**:
  `claimed 8.0 · [evidence: 📎file 🔗link] → [verified __] ✓/✗` per row —
  click the link/file → opens the actual proof → mark verified.
  "Accept all claimed" bulk button; blank claims hidden.
- **ORIC cross-reference**: rows fed by prefills expand to show the
  underlying VERIFIED register record (publication, grant…) — the
  institution already vouched for it, distinct from raw typed claims.
- Pen picture as a panel (not buried in a tab)
- The summary sheet shows their verified row filling up
- Verify/Return/Reject + mandatory reason inline

**Backend: small additions only** — API already returns sections,
subtotals, verified scores, prefills. Needs: `sar/page.tsx` rewrite,
sub-table grouping key on parameters, and the `external_url` evidence
type (§6.2).

## 6. Trust model — CIA triad + verification-of-truth

Typed entries are claims, never facts. The system's job is to make every
claim **provable, verifiable, and permanently recorded**.

### 6.1 CIA on the SAR — what's enforced today

| Pillar | Implemented | Gaps (Phase-7) |
|---|---|---|
| **Confidentiality** | SAR visible to owner + current desk + acted authorities (ro) + ORIC/auditor/admin; faculty → 404 on others' SARs; G-stage pen pictures stage-scoped; CNIC/bank masked | field encryption at rest; TLS; TOTP |
| **Integrity** | hash-chained `AuditEntry` on every action (`verify_audit` proves tampering); sha256 evidence version chains; frozen `SARSnapshot` on lock; claimed immutable post-submit; verified stored separately; server-side assignee resolution | — |
| **Availability** | Docker stack, Postgres, Redis, volume persistence | backups, monitoring, HA |

### 6.2 Verification-of-truth — the layered model

| # | Layer | Status |
|---|---|---|
| 1 | `requires_evidence` params — submit blocked until proof attached | ✅ live |
| 2 | ORIC prefill — year-round records already VERIFIED by ORIC feed claims; `prefilled` badge = institution-vouched | ✅ live |
| 3 | Source badges (manual / prefilled / authority) — verifier knows which rows need scrutiny | ✅ live |
| 4 | Verified-score column per parameter — authority accepts, not rubber-stamps | ✅ live |
| 5 | Wrong claim → Reject + mandatory reason → DISQUALIFIED (proforma rule) | ✅ live |
| 6 | **External-link evidence (`external_url`)** — faculty attaches clickable proof: journal/DOI page (D), award-letter URL (B), **LMS course link (A1.2 — the proforma itself demands "evidence available on LMS")**, NCBI accession (C6), conference page, Scopus/WoS profile. Verifier clicks → opens source → marks row | **build** |
| 7 | **Verifier checklist UI** — `claim · evidence → verified` per row, ✓ per row + "Accept all" | in §5 spec |
| 8 | **ORIC cross-reference panel** — prefilled rows expand to the underlying verified register record | in §5 spec |
| 9 | **Duplicate-claim detection** — same publication/grant claimed by two employees → flag on DOI/title/award-no match | **build** |

### 6.3 Result Certificate — unchallengeable final rating

The evaluated result (score/grade/increment) feeds promotions — it must be
**provable, not just stored**. Internal chains alone can't defeat a
malicious DBA; unchallengeability requires proof anchored **outside** the
system. Six layers:

| # | Layer | Mechanism |
|---|---|---|
| 1 | Base (done) | hash-chained audit · sha256 evidence · frozen snapshot · role-scoped writes · claimed/verified separation |
| 2 | **Signed result digest** | `ResultCertificate` on lock: `{sar_id, canonical result digest (sha256 of frozen snapshot JSON), template_version, chain_tip_hash, locked_at}` → **RSA-signed with server key**. Nobody can mint a valid signature for altered content. |
| 3 | **Public verification endpoint** | `/verify/<code>` — recomputes digest of frozen snapshot + signature check → `AUTHENTIC · locked <date> · outcome X`. Dossier PDF embeds **QR + certificate code** — any committee member scans and confirms the printed result is genuine (degree-verification model). |
| 4 | **External anchoring** | daily job signs audit-chain tip + all locked-result digests → **emailed to Registrar + ORIC + external mailbox**. Rewriting history then requires breaking the chain AND forging the key AND explaining the emailed digests — an off-system witness. |
| 5 | **Reproducible scoring proof** | `prove_result <sar>` re-scores from frozen inputs + the **template hash recorded at evaluation time** → math re-derives the grade. "Rules as they were on evaluation day" is provable. |
| 6 | **DB-level immutability** | Postgres: `REVOKE UPDATE,DELETE` on `auditentry`, `sarvalue`, `penpicture`, `evidenceversion`; LOCKED SARs reject updates except via reopen procedure — survives a compromised app account. |

Plus: dossier prints per category `claimed → verified → evidence sha256 →
verifier → timestamp → chain entry id` — every mark on the final rating
traces to a named authority + proof.

**Honest limit:** "absolute" is impossible for any software — this makes
fraud require simultaneous compromise of the signing key + database +
every external digest recipient, the standard e-notary/courts accept.

### 6.4 Per-employee digital signatures (e-sign, non-repudiation)

Every employee gets a **cryptographic identity stored on their profile** —
actions are *signed by the person*, not merely logged:

- **Keypair per user** at claim/onboarding: RSA-2048; public key on the
  profile (`signing_public_key`); private key stored **encrypted**
  (Fernet under a master KEK from env `SIGNING_KEK`, or wrapped by a
  password-derived key — design tradeoff: password-wrapped needs re-wrap
  on password change, KEK is simpler and still safe against DB-only theft)
- **Sign every decisive action** — submit / verify / approve / reject /
  pen-picture: `signature = RSA-sign(private_key, canonical(sar_id | action
  | score_digest | utc_timestamp))` stored on `WorkflowAction` + audit
  entry → **non-repudiation**: nobody can deny their act; signature
  verifies against their profile public key
- **Signature image** (private file on profile): stamped visually on the
  dossier beside "Digitally signed by <name> · cert <serial>" — human +
  cryptographic layer together
- **Certificate serial per user** — printable on documents; links the
  signature to their employee record
- Upgrades today's hash-stamp "e-sign" into a real signature;
  `cryptography` package, keys rotated on compromise via admin

### 6.5 Authority search & employee dossier (jurisdiction-scoped)

Seniors must pull any subordinate's record for evaluation — but only
**within their jurisdiction** (privacy stays enforced):

| Role | Can search & view |
|---|---|
| HoD | employees + SARs of **own department** |
| Dean | employees + SARs of **own faculty** |
| VC / Registrar / ORIC | university-wide |
| Admin / auditor | everything (audited) |
| Faculty | own only |

- `GET /people/employees/?search=<name|p_no|email>` — opened to authority
  scope (today HR-only); non-own results via masked public serializer
- `GET /sar/sars/?search=<name|p_no>` + `?employee=<id>` — scoped the same
  way (today: own + acted desks only)
- **`GET /people/employees/<id>/dossier/`** — the "evaluate a person in one
  screen" endpoint: masked profile + full SAR history (status, claimed/
  verified totals, grade, dossier link) + 5-year track + ORIC record
  counts — every access logged to audit (viewing is itself auditable)
- ⚠ **Bug to fix first:** `GET /sar/sars/?all=1` currently returns every
  SAR (incl. verified scores) to ANY authenticated user with no role
  check — must be gated to authority scope immediately.

### 6.6 Notification channels

| Channel | Status |
|---|---|
| In-app bell (`TASK_OPENED`, progress/return/reject/lock, ORIC, SLA) | ✅ live |
| Email via Celery + `EmailTemplate` + `NotificationPreference` | ✅ live (console backend until SMTP creds) |
| **Browser/OS push** (service worker + Web Push, VAPID keys) | **build** — notification plumbing already fans out to channels; push becomes the third delivery path, no redesign needed |

## 7. Formula coverage audit (SAR-2026)

**Implemented & tested:** A1.1 ratio `(taught ÷ approved) × 18` + practical
1.5cr rule · `weight × count` role matrices with per-item caps ·
MONEY_MILLION (marks-per-million × amount) · category caps + grand /100 ·
**dept override** (Math&Stat: B=10, E=10 via `alt_max_org_codes`) ·
cadre grade bands · increment thresholds (BPS 50/55/60/65 · TTS
60/70/75/80 + AP year-1-2 via designation history) · appreciation ≥80/85 ·
extra increment ≥90/95 · mandatory-G-"good" · no-double-claim (thesis ISSN
article vs D)

**Edge rules to verify against live data / harden:**
- A2 conditional: *<4 MS students → FYP cap becomes 10*; *<2 PG students or
  no MS/PhD program → weight = (teachers in dept ÷ BS students) × 15*
- Proportionate-A for TTS year-1/2 (no teaching/supervision yet)
- G1 constituent-college split (2 chair + 3 principal) — config exists,
  needs a seeded test
- "HoD marks A" on the summary sheet — our model: faculty claims A rows,
  HoD verifies + owns A1.2 authority-entered marks. Semantics match.

## 8. Roadmap — the sellable product

### Phase 1 — SAR pilot (NOW — the tender deliverable)
| # | Task | Status |
|---|---|---|
| 1 | `/sar` paper-faithful redesign (§5) — summary sheet, sub-tables, link-evidence, verifier checklist | **next** |
| 2 | `external_url` evidence type + duplicate-claim detection (§6.2 #6/#9) | **next** |
| 3 | Real employee import (HR CSV of ~686 records) | ✅ cmd exists — needs their real file |
| 4 | Real SMTP for OTP (their mail server creds) | config only |
| 5 | UAT with 1 department (e.g. Agronomy, ~20 faculty) | needs their nod |
| 6 | Dossier PDF = exact paper print (7-pager, signatures row) | partially done |
| 7 | Constituent-college split (G1: 2 chair + 3 principal) | model supports; needs seed config |
| 8 | Harden edge formulas (§7): A2 conditional caps, proportionate-A, verify each on live data | needs testing |
| 9 | **Result Certificate** — signed digest + QR verify endpoint + daily anchor email (§6.3) | **build** |
| 10 | **Per-employee digital signatures** — keypair on profile, sign actions, signature image on dossier (§6.4) | **build** |
| 11 | DB-level immutability — REVOKE UPDATE/DELETE on audit + locked-SAR tables (§6.3 #6) | migration |
| 12 | ⚠ **Fix `?all=1` SAR bypass** — any user reads all SARs today | **urgent** |
| 13 | Jurisdiction-scoped employee+SAR search + employee dossier endpoint (§6.5) | **build** |
| 14 | **Batch A workflow correctness** (§9.A): task-dedup on resubmit, vacant-post fallback+alert, skip-self rule, `save_verified` pending-task gate | **build** |
| 15 | **Batch B access hygiene** (§9.A): ORIC evidence scoping, link validation, prefill merge, jurisdiction on reopen/grieve | **build** |
| 16 | **Batch C hardening** (§9.A): upload caps, repair governance, cooldowns, retention job | next cycle |
| 17 | Bulk authority actions + per-SAR activity timeline (§9.B) | next cycle |

### Phase 2 — Institution-wide workflow
- Role screens for Registrar/HR (today Django admin is the stopgap)
- **Browser/OS push notifications** — service worker + Web Push/VAPID;
  third delivery channel on the existing notification fanout (§6.6)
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

## 9. Engineering audit — findings & fix batches (2026-11-24)

Full code-path review (all viewsets, workflow services, engine, evidence ACL,
models). Items verified clean are listed so the review's coverage is clear.

### A. Confirmed bugs

| # | Issue | Where | Impact |
|---|---|---|---|
| 1 | `?all=1` returns ALL SARs+verified scores to any authenticated user — no role check | `sar/views.py get_queryset` | confidentiality breach — **live now** |
| 2 | Resubmit after RETURN → duplicate pending tasks: RETURN re-opens prev-stage task AND `start_workflow` opens a new task on a new instance; stale task acts on dead instance | `services.act` RETURN + `sar/views.submit` | same SAR twice on one desk |
| 3 | `assignee=None` dead-end — vacant post → invisible task → SAR stuck forever, no alert | `services._open_task` (assignees=[None]) | silent stall at 50-dept scale |
| 4 | Self-verification: post-holder IS the subject → task lands on own desk; `act()` has no owner check → self-approve (proforma requires superior) | `services.resolve_assignees` + `act` | violates the paper's own rule |
| 5 | `save_verified` not stage-gated — anyone with read access (incl. already-acted authorities) can rewrite verified scores post-action | `sar/views.save_verified` | silent post-hoc score edits |
| 6 | ORIC blanket evidence access — `_can_view` gives ORIC role every file, linked or not | `evidence/views._can_view` | over-broad download rights |
| 7 | Evidence `link` unvalidated — any model+object_id → attach files to others' records | `evidence/views.link` | record pollution / fake proof |
| 8 | `prefill` overwrites user-typed values silently (`update_or_create` unconditional) | `sar/engine.prefill_sar` | data loss on click |
| 9 | `decide_reopen`/`decide_grievance` role-only — Dean of Faculty A can reopen Faculty B's SAR | `sar/views` | jurisdiction leak |
| 10 | Upload: no size cap, no MIME whitelist | `evidence/views.upload` | storage exhaustion / bad types |
| 11 | `verify_audit --repair` silently re-chains — could mask tampering | `verify_audit` | governance hole — repair must itself be audited |
| 12 | Reopen/grievance spam — no cooldown | `sar/views` | queue flooding |

**Fix batches:**
- **Batch A (workflow correctness):** #1 scope-gate, #2 cancel old pending
  tasks on resubmit (+RETURN lands on owner, not prev stage), #3 vacant-post
  fallback → next resolvable authority + admin alert, #4 skip-self → superior,
  #5 pending-task gate on save_verified
- **Batch B (access hygiene):** #6 ORIC evidence→linked-records only, #7
  validate link targets are editable by caller, #8 prefill merges (never
  overwrites user edits — fill empty only, mark conflicts), #9 jurisdiction
  on reopen/grievance decisions
- **Batch C (hardening):** #10 upload caps+MIME list, #11 repair governance
  (confirm + audit the repair), #12 cooldowns, delegation-loop guard,
  audit/notification retention job

### B. Scale / UX gaps (tender lens)

- **Bulk authority actions** — Dean verifying ~80 SARs one-by-one won't fly;
  need bulk "accept claimed" + filtered queue
- **Per-SAR activity timeline** — audit data exists; surface "who touched
  this SAR when" on the SAR page for owner+authorities (trust feature)
- **Delegation loops** (A→B→A) unguarded
- **Retention jobs** — audit/notifications unbounded (§15 wants retention config)
- **Cycle management UI** — open/close cycles, deadlines, routing rules:
  Django admin today, needs HR screens
- **JWT in localStorage** — XSS-exfiltable; rotation+blacklist pending
- **e-sign stamp** = sha256 of public inputs — forgeable (superseded by §6.4)
- **Employee transfer mid-cycle** — resolves authority at task-open (new
  dept's HoD gets it) — accepted behavior, document it

### C. Verified clean this pass

Deadline keys match seed (`faculty`/`hod_review`/`dean_review`/`vc_review` —
submit gate works) · snapshots preserved across relock · `pick_definition`
priority+fallback · inbox `?all=1` staff-gated · `save_verified` blocks the
subject · `SARPerformanceYear` idempotent on relock · parallel-stage
sibling-cancel · section weights = docx (A40 B15 C7 D13 E5 F10 G10 = 100)
· 80 params seeded

**Still unverified:** param-by-param seed vs docx text diff (weights/labels)
— needs SME review pass; A2 conditional caps + proportionate-A live behavior.

## 10. Risks / things only you can supply

1. **Real employee master data** (P.No, CNIC, email, dept, designation) —
   `import_employees` is ready; we need their HR export
2. **SMTP credentials** — OTP emails currently print to console
3. **Arts/Hum/SS proforma document**
4. **Naming**: "UNI-MASS" is a working title — product name/logo/branding
5. **Their current SAR portal** — does SIS already have a SAR module we're
   replacing? Worth asking before the demo
6. **Grade-band merged cells** (Assoc/Prof ≤40, 70–79 — confirm my reading)
7. **Where it runs** — on-prem server vs hosted; affects install/backup plan
8. **SME review of seeded proforma** — 80 params seeded vs docx; needs a
   domain expert's line-by-line pass (labels, weights, caps, footnotes)
9. **Signature images** — for §6.4 dossier stamps, collect faculty scanned
   signatures (private evidence type, HR upload)
10. **Signing-key policy** (§6.4) — server KEK (simple) vs password-wrapped
    keys (stronger, re-wrap on password change) — decide before build
11. **Push provider** — self-hosted Web Push (VAPID, free) vs a paid
    service; works offline-PWA either way

## 11. My recommended next moves (in order)

1. **Rebuild `/sar` as the paper-faithful form (§5)** — biggest perceived-value
   win; it's what they'll judge in the demo
2. **`external_url` evidence + verifier checklist (§6.2)** — turns "typed
   claims" into "clickable proof" — answers the exact question raised in
   discussion (how does the hierarchy verify truth)
3. **Get 1 real department's data** + import → real UAT
4. **Dossier pixel-match to the paper 7-pager** (signature rows, tick boxes)
5. **Show them the audit + evidence chain** — that's the "can't do on paper"
   moment that sells digitalization
6. Lock down Phase-1 scope, then Phase-2 forms via the template engine
