# UNI-MASS local demo users, roles, and workflow guide

Generated: 2026-12-08 14:50 UTC-04:00
Environment: local Docker development environment
Source: live PostgreSQL database behind `api`
Tenant under test: **University of Agriculture, Faisalabad (`uaf`)**

> These are fabricated local/demo accounts only. They use `.test` email domains and do not represent real university people. Passwords are listed deliberately because testers need them for the local demo environment. Never reuse these credentials or this account inventory in production.

## 1. Current inventory summary

| Metric | Count / state |
|---|---:|
| Total login users | 20 |
| Platform owner users | 1 |
| UAF tenant users | 19 |
| Old `north-test` users | 0 |
| Users linked to employee records | 19 |
| Login-only users without employee records | 1 — the platform owner |
| Active authority/post holders | 5 |
| Django staff users | 1 — owner only |
| Django superusers | 1 — owner only |
| Tenant users with Django staff/superuser flags | 0 |
| Orphaned media files | 0 |

Current active authority holders:

| Authority post | Holder | Scope/connection |
|---|---|---|
| Director ORIC | `oric.director@uaf.test` | Office of Research, Innovation & Commercialization |
| Dean — Faculty of Sciences | `dean.sci@uaf.test` | Faculty of Sciences |
| Chairman/Director — Department of Computer Science | `hod.cs@uaf.test` | Department of Computer Science |
| Principal — Constituent College Toba Tek Singh / PARS | `principal.tts@uaf.test` | TTS constituent college |
| Vice Chancellor | `vc@uaf.test` | Whole university |

## 2. How testers should use this file

1. Open the portal at `http://localhost:3000/login`.
2. Sign in with one account at a time. Use incognito/private windows when testing two users together.
3. Follow the workflow scenarios in section 9 instead of randomly clicking; they show which accounts are connected.
4. Use negative tests as well: a user should not receive another role's menu, desk, export, or platform access.
5. If you create additional users through **Directory → + Quick test user**, those new users are not part of this static inventory until this file is regenerated. After using **Directory → + Quick test user**, click **Complete full profile** or open `/admin/employees` as the university admin to fill CNIC, dates, bio, contact, and HR/master data.
6. Do not use `owner@test.dev` for normal university workflow testing. The owner is outside the university tenant and has no UAF employee profile.
7. The guide page itself is restricted to `owner@test.dev` and `admin@uaf.test`. Registrar/HR, ORIC, faculty, and other university users receive a restricted-access response because the page contains demo credentials.

Main frontend routes:

| Route | Purpose |
|---|---|
| `/login` | sign in |
| `/` | role-aware dashboard |
| `/events` | Data Pool activity capture |
| `/directory` | employee directory and development quick-account tool |
| `/oric` | ORIC verification desk/register access |
| `/workspace` | personal workspace/agenda |
| `/reports` | personal efficiency/report view |
| `/sar` | SAR proforma when `NEXT_PUBLIC_ENABLE_SAR=1` |
| `/settings` | account, security, preferences, tenant settings for authorized admins |
| `/admin/employees` | HR/admin employee master-profile editor, verification, and change-request decisions |
| `/user-guide` | restricted tester account/workflow guide — platform owner and university system administrator only |
| `/platform` | platform-owner console only |
| `/sysadmin` | raw Django database console — platform owner only |

## 3. Platform owner account

| Ref | Username | Login email | Password | Employee record | Django flags | Access role |
|---:|---|---|---|---|---|---|
| 1 | `owner` | `owner@test.dev` | `Test@12345` | none | staff + superuser | `PLATFORM_ADMIN` / university scope / tenant-less |

### Owner permissions

`owner@test.dev` can:

- use `/platform` and platform APIs;
- view and manage tenant/university records;
- inspect tenant staff, datapool, reports, and SAR outputs;
- create a new tenant and its first university admin;
- impersonate a tenant admin/registrar for support testing;
- use `/sysadmin` with full Django administration permissions;
- cross tenant boundaries deliberately as the SaaS operator.

`owner@test.dev` cannot meaningfully act as a UAF faculty member because there is no linked UAF employee profile.

### Owner boundary test

These are expected results:

| Action | Expected |
|---|---|
| Owner opens `/sysadmin/` | success |
| Owner opens `/platform` | success |
| `admin@uaf.test` opens `/sysadmin/` | blocked |
| `admin@uaf.test` calls platform tenant API | `403 Platform owner only` |
| Old `admin@north.test` login | `401` because the retired tenant/user set was erased |

## 4. UAF login inventory

All 19 UAF accounts currently use password `Test@12345`.

Reference numbers below are documentation sequence numbers only; database IDs can differ between local and hosted environments. Use the login email, username, or employee number as the stable identifier.

| Ref | Username | Login email | Password | Employee | Substantive designation | Home department/unit | Access role and scope | Active authority/post |
|---:|---|---|---|---|---|---|---|---|
| 1 | `uaf.admin` | `admin@uaf.test` | `Test@12345` | `UAF-0001` | Administrative Officer | IT Resource Center & Data Bank (`ITRCDB`) | `ADMIN` / university | — |
| 2 | `uaf.registrar` | `registrar@uaf.test` | `Test@12345` | `UAF-0002` | Registrar | Office of the Registrar (`REGISTRAR-OFFICE`) | `REGISTRAR` / university | — |
| 3 | `uaf.hr` | `hr.director@uaf.test` | `Test@12345` | `UAF-0003` | Director | Directorate of Human Resource (`HR-DIR`) | `REGISTRAR` / university | — |
| 4 | `uaf.treasurer` | `treasurer@uaf.test` | `Test@12345` | `UAF-0004` | Treasurer | Office of the Treasurer (`TREASURER-OFFICE`) | `FACULTY` / self | — |
| 5 | `uaf.controller` | `controller@uaf.test` | `Test@12345` | `UAF-0005` | Controller of Examinations | Office of the Controller of Examinations (`CONTROLLER-EXAM`) | `FACULTY` / self | — |
| 6 | `uaf.qec` | `qec.director@uaf.test` | `Test@12345` | `UAF-0006` | Director | Directorate of Quality Enhancement (`QEC`) | `FACULTY` / self | — |
| 7 | `uaf.oric.director` | `oric.director@uaf.test` | `Test@12345` | `UAF-0007` | Professor | Computer Science (`CS`) / Faculty of Sciences (`SCI`) | `ORIC` / university | Director ORIC |
| 8 | `uaf.oric.rdo` | `oric.rdo@uaf.test` | `Test@12345` | `UAF-0008` | Manager | Research Development & Operations Wing (`ORIC-RDO`) | `ORIC` / university | — |
| 9 | `uaf.oric.innovation` | `oric.innovation@uaf.test` | `Test@12345` | `UAF-0009` | Research Officer | Innovation Wing (`ORIC-INNOVATION`) | `ORIC` / university | — |
| 10 | `uaf.oric.commercial` | `oric.commercial@uaf.test` | `Test@12345` | `UAF-0010` | Manager | Research Commercialization & Entrepreneurship Wing (`ORIC-COMMERCIALIZATION`) | `ORIC` / university | — |
| 11 | `uaf.dean.sci` | `dean.sci@uaf.test` | `Test@12345` | `UAF-0011` | Professor | Computer Science (`CS`) / Faculty of Sciences (`SCI`) | `DEAN` / faculty | Dean — Faculty of Sciences |
| 12 | `uaf.hod.cs` | `hod.cs@uaf.test` | `Test@12345` | `UAF-0012` | Associate Professor | Computer Science (`CS`) / Faculty of Sciences (`SCI`) | `HOD` / department | Chairman/Director — Computer Science |
| 13 | `uaf.principal.tts` | `principal.tts@uaf.test` | `Test@12345` | `UAF-0013` | Professor | Constituent College Toba Tek Singh / PARS (`TTS-COLLEGE`) | `PRINCIPAL` / campus | Principal — TTS College |
| 14 | `uaf.vc` | `vc@uaf.test` | `Test@12345` | `UAF-0014` | Professor | Computer Science (`CS`) / Faculty of Sciences (`SCI`) | `VC` / university | Vice Chancellor |
| 15 | `uaf.faculty1` | `faculty1@uaf.test` | `Test@12345` | `UAF-0015` | Assistant Professor | Computer Science (`CS`) / Faculty of Sciences (`SCI`) | `FACULTY` / self | — |
| 16 | `uaf.faculty2` | `faculty2@uaf.test` | `Test@12345` | `UAF-0016` | Lecturer | Computer Science (`CS`) / Faculty of Sciences (`SCI`) | `FACULTY` / self | — |
| 17 | `uaf.faculty3` | `faculty3@uaf.test` | `Test@12345` | `UAF-0017` | Associate Professor | Botany (`BOTANY`) / Faculty of Sciences (`SCI`) | `FACULTY` / self | — |
| 18 | `uaf.auditor` | `auditor@uaf.test` | `Test@12345` | `UAF-0018` | Administrative Officer | Monitoring & Evaluation (`MONITORING-EVAL`) | `AUDITOR` / university | — |
| 19 | `uaf.grievance` | `grievance@uaf.test` | `Test@12345` | `UAF-0019` | Professor | Computer Science (`CS`) / Faculty of Sciences (`SCI`) | `GRIEVANCE` / university | — |


## 5. Per-account testing purpose

| Account | Use this account to test |
|---|---|
| `owner@test.dev` | platform console, tenant inspection, platform reports, owner-only `/sysadmin`, cross-tenant boundaries |
| `admin@uaf.test` | tenant administration, quick-account provisioning, directory administration, org/workflow configuration, tenant settings, fallback routing desk |
| `registrar@uaf.test` | HR/registrar employee administration, profile change decisions, quick-account provisioning, fallback routing desk |
| `hr.director@uaf.test` | HR-office perspective; currently same broad `REGISTRAR` application permission group as Registrar |
| `treasurer@uaf.test` | non-teaching office self-service boundary; useful negative test for admin/ORIC functions |
| `controller@uaf.test` | non-teaching office self-service boundary; useful negative test for admin/ORIC functions |
| `qec.director@uaf.test` | QEC office identity; currently self-service only until a dedicated QEC permission module exists |
| `oric.director@uaf.test` | ORIC verification, Professor holding Director ORIC as additional charge, ORIC leadership visibility |
| `oric.rdo@uaf.test` | ORIC verification as Research Development & Operations wing staff |
| `oric.innovation@uaf.test` | ORIC verification as Innovation wing staff |
| `oric.commercial@uaf.test` | ORIC verification as Commercialization & Entrepreneurship wing staff |
| `dean.sci@uaf.test` | second SAR verification stage, faculty-scoped visibility, Dean/G2 tests |
| `hod.cs@uaf.test` | first SAR verification stage, department-scoped visibility, HoD/G1 tests |
| `principal.tts@uaf.test` | constituent-college authority visibility; negative test that Principal is not in current SAR chain |
| `vc@uaf.test` | final SAR approval/lock, university-wide oversight, reopen/grievance decisions |
| `faculty1@uaf.test` | main happy-path faculty test: profile, Data Pool, ORIC submission, SAR chain |
| `faculty2@uaf.test` | second CS faculty user for parallel/duplicate/concurrent workflow testing |
| `faculty3@uaf.test` | Botany routing-gap test because no active seeded Botany HoD exists |
| `auditor@uaf.test` | oversight/export visibility without being a workflow approver |
| `grievance@uaf.test` | grievance and reopen decision workflow |

## 6. Permission model testers must understand

UNI-MASS separates four concepts:

| Concept | Meaning | Example |
|---|---|---|
| Login user | Authentication identity | `faculty1@uaf.test` |
| Employee profile | HR/personnel record | `UAF-0015`, Assistant Professor, CS |
| Access role | Application permission | `FACULTY`, `ORIC`, `HOD` |
| Authority post | Organizational responsibility | Chairman CS, Dean SCI, Director ORIC |

A person's access role and organizational authority are related but not identical. Example: `oric.director@uaf.test` is substantively a Professor in Computer Science, has `ORIC` system access, and separately holds the active **Director ORIC** authority post.

Django `is_staff`/`is_superuser` are not tenant-admin roles. They are reserved for the platform owner and `/sysadmin` only.

### Access-role matrix

| Role | Typical accounts | Main permissions / visibility | Important restrictions |
|---|---|---|---|
| `PLATFORM_ADMIN` | `owner@test.dev` | Cross-tenant platform console, tenant provisioning, platform reports, `/sysadmin` when also Django superuser | Not a university employee; not part of tenant SAR chain |
| `ADMIN` | `admin@uaf.test` | University administration, directory, employee master records, quick test accounts, org/workflow configuration, tenant settings, reports, all SARs, ORIC verification fallback | No `/sysadmin`; no platform API |
| `REGISTRAR` | `registrar@uaf.test`, `hr.director@uaf.test` | Same tenant-administration permission group as admin in current backend logic, especially HR/directory/profile/change-request workflows | No `/sysadmin`; no platform API |
| `ORIC` | `oric.director@uaf.test`, `oric.rdo@uaf.test`, `oric.innovation@uaf.test`, `oric.commercial@uaf.test` | ORIC register visibility, verification/rejection/query of claimed records, ORIC-related reporting/export | Not HR administrators; cannot provision quick accounts unless separately given ADMIN/REGISTRAR |
| `HOD` | `hod.cs@uaf.test` | Department-scoped directory/SAR visibility and first SAR verification desk for their department | Cannot act outside their department jurisdiction |
| `DEAN` | `dean.sci@uaf.test` | Faculty-scoped directory/SAR visibility and second SAR verification desk | Dean jurisdiction is limited to their faculty |
| `PRINCIPAL` | `principal.tts@uaf.test` | Campus/constituent-college role and active principal authority | Not part of the current seeded SAR chain |
| `VC` | `vc@uaf.test` | University-wide visibility, final SAR approval/lock stage, reopen/grievance authority | Should not perform department-level data entry for faculty |
| `FACULTY` | teaching and some non-teaching office users | Self-service profile, Data Pool, own reports, own SAR, attendance/workspace | Cannot verify their own records or access university-wide administration |
| `AUDITOR` | `auditor@uaf.test` | University-wide read/scoped oversight where implemented; can export SAR results | Not a workflow approver by default |
| `GRIEVANCE` | `grievance@uaf.test` | University-wide SAR visibility where implemented; can decide reopen requests and grievances | Not a routine SAR approver |

Important naming note: `FACULTY` means employee self-service access. It does not necessarily mean teaching faculty. For example, Treasurer and Controller currently use `FACULTY` only because there are not yet separate finance/examination access modules.

## 7. Organizational connections

### Computer Science academic chain

```text
faculty1@uaf.test  (Assistant Professor, CS)
faculty2@uaf.test  (Lecturer, CS)
        │
        ▼
Department of Computer Science
Chairman/Director: hod.cs@uaf.test
        │
        ▼
Faculty of Sciences
Dean: dean.sci@uaf.test
        │
        ▼
University
Vice Chancellor: vc@uaf.test
```

This is the main happy-path SAR test chain.

### Botany routing-gap chain

```text
faculty3@uaf.test  (Associate Professor, Botany)
        │
        ▼
Department of Botany
No active seeded Chairman/Director holder
        │
        ▼
Routing gap fallback: tenant ADMIN/REGISTRAR desk
```

Use `faculty3@uaf.test` to test what happens when a required authority post is vacant. The file should not silently disappear; the workflow falls back to the university admin/registrar desk and sends routing-gap notifications.

### ORIC office structure

```text
Director ORIC: oric.director@uaf.test
        │
        ├── Research Development & Operations Wing
        │   └── oric.rdo@uaf.test
        ├── Innovation Wing
        │   └── oric.innovation@uaf.test
        └── Research Commercialization & Entrepreneurship Wing
            └── oric.commercial@uaf.test
```

The ORIC Director is substantively a Professor in Computer Science holding Director ORIC as additional charge. The three wing users are non-teaching ORIC office staff.

The reporting population follows academic designation, not merely the `FACULTY` access role. Academic designations such as Lecturer, Assistant Professor, Associate Professor, and Professor enter HEC/faculty-oriented reporting. Non-teaching ORIC wing staff and administrative-office staff are excluded from faculty-reporting populations. A Professor such as `oric.director@uaf.test` remains academic faculty while also carrying Director ORIC as additional charge.

### Administration offices

| Office | Seeded person | Current access consequence |
|---|---|---|
| IT Resource Center & Data Bank | `admin@uaf.test` | `ADMIN` tenant administration |
| Office of the Registrar | `registrar@uaf.test` | `REGISTRAR` tenant administration |
| Directorate of Human Resource | `hr.director@uaf.test` | `REGISTRAR` tenant administration |
| Office of the Treasurer | `treasurer@uaf.test` | self-service only at present |
| Controller of Examinations | `controller@uaf.test` | self-service only at present |
| Directorate of Quality Enhancement | `qec.director@uaf.test` | self-service only at present |
| Monitoring & Evaluation | `auditor@uaf.test` | audit/oversight role |

## 8. Workflow connections

### ORIC datapool verification workflow

Use this for publications, grants, projects, patents, awards, supervision, outreach, consultancies, technologies, linkages, disclosures, teaching/course records, professional service, and faculty development.

```text
Faculty user creates record as DRAFT
        │
        ▼
Faculty submits record → CLAIMED
        │
        ▼
ORIC role holder reviews it
        │
        ├── verify → VERIFIED and locked
        ├── query  → QUERIED, returned for clarification/correction
        └── reject → REJECTED with reason
```

Expected accounts:

| Step | Account |
|---|---|
| Create/submit publication | `faculty1@uaf.test` or `faculty2@uaf.test` |
| Verify/query/reject | `oric.director@uaf.test`, `oric.rdo@uaf.test`, `oric.innovation@uaf.test`, or `oric.commercial@uaf.test` |
| Confirm locked status | return to the faculty account |

Current implementation treats all `ORIC` role holders as verification-office users, not only the Director ORIC. `ADMIN` can also verify as an administrative fallback; ordinary faculty, Registrar, and HR cannot verify merely because of their office identity.

### SAR approval workflow

Seeded workflow: **UAF SAR chain**, version 1.

| Stage | Resolver | Seeded actor for CS faculty | Allowed actions |
|---:|---|---|---|
| 1 — HoD verification & G1 | Holder of `HOD` post in subject's org unit or parent | `hod.cs@uaf.test` | verify, score, return, forward |
| 2 — Dean verification & G2 | Holder of `DEAN` post for subject's faculty | `dean.sci@uaf.test` | verify, score, return, forward |
| 3 — VC approval & lock | User with `VC` role | `vc@uaf.test` | approve, score, return |

Expected happy path for `faculty1@uaf.test` or `faculty2@uaf.test`:

```text
faculty submits SAR
  → hod.cs@uaf.test desk
  → dean.sci@uaf.test desk
  → vc@uaf.test desk
  → locked/finalized
```

Expected edge path for `faculty3@uaf.test`:

```text
faculty submits SAR
  → no active Botany HoD found
  → ADMIN/REGISTRAR fallback desk
  → after fallback action, normal Dean/VC chain continues
```

### Reopen and grievance connections

| Action | Who files | Who can decide |
|---|---|---|
| SAR reopen request | faculty subject | tenant admin, Registrar, VC, Grievance role; Dean only within own faculty |
| SAR grievance | faculty subject | Grievance role, VC, Registrar, tenant admin |

Seeded grievance tester:

```text
grievance@uaf.test
```

Seeded auditor/oversight tester:

```text
auditor@uaf.test
```

## 9. Recommended tester scenarios

### Scenario A — access-control smoke test

1. Login as `owner@test.dev` / `Test@12345`.
2. Confirm `/platform` works and `/sysadmin/` works.
3. Logout.
4. Login as `admin@uaf.test` / `Test@12345`.
5. Confirm normal portal works.
6. Confirm `/sysadmin/` is blocked and platform tenant APIs return 403.
7. Try old `admin@north.test` / `Test@12345`; expected result is login failure.

### Scenario B — quick test-account provisioning

1. Login as `admin@uaf.test` or `registrar@uaf.test`.
2. Open `/directory`.
3. Click **+ Quick test user**.
4. Create a test faculty member in Computer Science.
5. Copy the generated login.
6. Login in a private window and confirm dashboard/profile/Data Pool access.
7. Repeat as `faculty1@uaf.test`; the backend should reject provisioning because ordinary faculty are not tenant administrators.

Useful validation cases:

| Test | Expected |
|---|---|
| Create ordinary ORIC member in ORIC wing | succeeds when done by admin/registrar |
| Create Professor + Director ORIC additional charge | succeeds only if Director ORIC post is vacant and role is `ORIC` |
| Create second active holder for same leadership post | `409` conflict |
| Create platform owner from tenant shortcut | `400` blocked |
| Faculty tries to create account | `403` blocked |

### Scenario C — ORIC record lifecycle

1. Login as `faculty1@uaf.test`.
2. Open `/events` / Data Pool.
3. Create a publication as draft and submit it.
4. Login as `oric.director@uaf.test`.
5. Open `/oric` and verify the claimed record.
6. Return to `faculty1@uaf.test` and confirm it is verified/locked.
7. Repeat with a second record and use query/reject to test the correction loop.

### Scenario D — SAR happy path

1. Ensure the faculty profile is complete.
2. Login as `faculty1@uaf.test` and submit the SAR.
3. Login as `hod.cs@uaf.test`; confirm the file is on the HoD desk and act on it.
4. Login as `dean.sci@uaf.test`; confirm the file reaches the Dean desk and act on it.
5. Login as `vc@uaf.test`; approve/lock.
6. Return to `faculty1@uaf.test`; confirm final status and locked behavior.

### Scenario E — SAR routing gap

1. Login as `faculty3@uaf.test` and submit the SAR.
2. Because Botany has no active seeded HoD, check the admin/registrar inbox.
3. Confirm the fallback task and routing-gap notification.
4. Act from the fallback desk and continue through Dean/VC.

### Scenario F — reporting and oversight

Use these accounts:

| Purpose | Accounts |
|---|---|
| Tenant workbook exports | `admin@uaf.test`, Registrar/HR (`registrar@uaf.test`, `hr.director@uaf.test`), all ORIC users, `dean.sci@uaf.test`, `vc@uaf.test` |
| SAR CSV export | tenant admin, Registrar/HR, all ORIC users, Dean, VC, Auditor |
| Audit/oversight visibility | `auditor@uaf.test` |
| Platform-level reports | `owner@test.dev` |

Negative test: ordinary faculty should not receive institutional workbook export access merely because they can see their own report.

## 10. Django administration and production boundary

| Surface | Allowed user |
|---|---|
| UNI-MASS tenant portal | UAF tenant users according to their roles |
| UNI-MASS platform console `/platform` | tenant-less `PLATFORM_ADMIN` owner |
| Raw Django admin `/sysadmin` | only active tenant-less Django superuser with tenant-less `PLATFORM_ADMIN` — currently `owner@test.dev` |

No UAF user is Django staff or superuser. This is deliberate. University administrators should administer the university through application screens, not the raw cross-tenant database console.

## 11. Reprovisioning and cleanup notes

Recreate/repair the UAF hierarchy, workflow, cycle, employee records, roles, and seeded passwords with:

```bash
docker compose exec api python manage.py seed_uaf_demo
```

Important effects:

- resets the 19 seeded UAF passwords to `Test@12345`;
- repairs/creates UAF roles, employee records, authority assignments, workflow, and SAR cycle;
- does not recreate the erased `north-test` tenant in the live database;
- does not delete extra quick-test users created manually through Directory.

Create/update the platform owner explicitly with:

```bash
docker compose exec api python manage.py create_platform_owner \
  --email owner@test.dev \
  --password 'Test@12345' \
  --username owner
```

The owner command makes the owner tenant-less, Django staff, Django superuser, and holder of the tenant-less `PLATFORM_ADMIN` role. Do not run this pattern for university users.

## 12. Current known limitations testers should not mistake for bugs

- `treasurer@uaf.test`, `controller@uaf.test`, and `qec.director@uaf.test` currently have self-service access only because dedicated finance/examination/QEC permission modules are not implemented yet.
- `principal.tts@uaf.test` is an active organizational authority but is not part of the current seeded SAR chain.
- All `ORIC` role holders can verify ORIC records; verification is not restricted only to the Director ORIC.
- `hr.director@uaf.test` currently shares the broad `REGISTRAR` application role, so HR and Registrar have overlapping administrative power in this demo build.
- `/sar` visibility in the frontend depends on `NEXT_PUBLIC_ENABLE_SAR=1`; backend workflow/data can exist even when the navigation item is hidden.
