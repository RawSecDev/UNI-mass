# UNI-MASS user inventory

Generated: 2026-12-08 14:22 UTC-04:00
Environment: local Docker development environment
Source: live PostgreSQL database behind `api`

This is the clean user inventory after the retired `north-test` tenant was fully erased and the new **University of Agriculture, Faisalabad (`uaf`)** tenant user set was created.

> All fabricated UAF tenant users currently use the development password `Test@12345`. These are synthetic `.test` accounts for local/demo use only, never real university users. Password hashes are not included.

## Summary

| Metric | Count |
|---|---:|
| Total login users | 20 |
| Platform-level users | 1 |
| UAF tenant users | 19 |
| Old `north-test` tenant users | 0 |
| Active users | 20 |
| Django staff users | 1 |
| Django superusers | 1 |
| Tenant users with Django staff/superuser flags | 0 |
| Users linked to employee records | 19 |
| Login-only users without employee records | 1 |
| Active authority/post holders | 5 |
| Old `north-test` tenant rows | 0 |
| Orphaned validation/smoke artifacts | 0 |
| Orphaned media files | 0 |

Current active authority holders:

- `oric.director@uaf.test` — Director ORIC
- `dean.sci@uaf.test` — Dean, Faculty of Sciences
- `hod.cs@uaf.test` — Chairman/Director, Department of Computer Science
- `principal.tts@uaf.test` — Principal, Constituent College Toba Tek Singh / PARS
- `vc@uaf.test` — Vice Chancellor

## Platform-level user

| DB ID | Username | Login email / user ID | Display name | Active | Django staff | Django superuser | Roles / access | Employee record | Authority / post |
|---:|---|---|---|---|---|---|---|---|---|---|
| 1 | `owner` | `owner@test.dev` | — | yes | yes | yes | `PLATFORM_ADMIN` / university | — | — |

## University of Agriculture, Faisalabad users

Tenant code: `uaf`
Tenant name: **University of Agriculture, Faisalabad**
Tenant status/plan: `ACTIVE` / `enterprise`

| DB ID | Username | Login email / user ID | Display name | Django staff | Roles / access | Employee record | Authority / post |
|---:|---|---|---|---|---|---|---|
| 19 | `uaf.admin` | `admin@uaf.test` | UAF System Administrator | no | `ADMIN` / university, `ITRCDB` | `UAF-0001` — Administrative Officer — IT Resource Center & Data Bank | — |
| 20 | `uaf.registrar` | `registrar@uaf.test` | UAF Registrar | no | `REGISTRAR` / university, `REGISTRAR-OFFICE` | `UAF-0002` — Registrar — Office of the Registrar | — |
| 21 | `uaf.hr` | `hr.director@uaf.test` | UAF Director Human Resource | no | `REGISTRAR` / university, `HR-DIR` | `UAF-0003` — Director — Directorate of Human Resource | — |
| 22 | `uaf.treasurer` | `treasurer@uaf.test` | UAF Treasurer | no | `FACULTY` / self, `TREASURER-OFFICE` | `UAF-0004` — Treasurer — Office of the Treasurer | — |
| 23 | `uaf.controller` | `controller@uaf.test` | UAF Controller of Examinations | no | `FACULTY` / self, `CONTROLLER-EXAM` | `UAF-0005` — Controller of Examinations — Office of the Controller of Examinations | — |
| 24 | `uaf.qec` | `qec.director@uaf.test` | UAF Director QEC | no | `FACULTY` / self, `QEC` | `UAF-0006` — Director — Directorate of Quality Enhancement | — |
| 25 | `uaf.oric.director` | `oric.director@uaf.test` | Professor UAF ORIC Director | no | `ORIC` / university, `ORIC` | `UAF-0007` — Professor — CS / SCI | Active: Director ORIC |
| 26 | `uaf.oric.rdo` | `oric.rdo@uaf.test` | UAF ORIC Research Operations Manager | no | `ORIC` / university, `ORIC-RDO` | `UAF-0008` — Manager — Research Development & Operations Wing | — |
| 27 | `uaf.oric.innovation` | `oric.innovation@uaf.test` | UAF ORIC Innovation Officer | no | `ORIC` / university, `ORIC-INNOVATION` | `UAF-0009` — Research Officer — Innovation Wing | — |
| 28 | `uaf.oric.commercial` | `oric.commercial@uaf.test` | UAF ORIC Commercialization Manager | no | `ORIC` / university, `ORIC-COMMERCIALIZATION` | `UAF-0010` — Manager — Research Commercialization & Entrepreneurship Wing | — |
| 29 | `uaf.dean.sci` | `dean.sci@uaf.test` | UAF Dean Faculty of Sciences | no | `DEAN` / faculty, `DEAN-SCI` | `UAF-0011` — Professor — CS / SCI | Active: Dean — Faculty of Sciences |
| 30 | `uaf.hod.cs` | `hod.cs@uaf.test` | UAF Chairman Computer Science | no | `HOD` / department, `CS` | `UAF-0012` — Associate Professor — CS / SCI | Active: Chairman/Director — Department of Computer Science |
| 31 | `uaf.principal.tts` | `principal.tts@uaf.test` | UAF Principal TTS College | no | `PRINCIPAL` / campus, `TTS-COLLEGE` | `UAF-0013` — Professor — Constituent College Toba Tek Singh / PARS | Active: Principal — Constituent College Toba Tek Singh / PARS |
| 32 | `uaf.vc` | `vc@uaf.test` | UAF Vice Chancellor | no | `VC` / university | `UAF-0014` — Professor — CS / SCI | Active: Vice Chancellor |
| 33 | `uaf.faculty1` | `faculty1@uaf.test` | UAF Faculty One | no | `FACULTY` / self, `CS` | `UAF-0015` — Assistant Professor — CS / SCI | — |
| 34 | `uaf.faculty2` | `faculty2@uaf.test` | UAF Faculty Two | no | `FACULTY` / self, `CS` | `UAF-0016` — Lecturer — CS / SCI | — |
| 35 | `uaf.faculty3` | `faculty3@uaf.test` | UAF Faculty Three | no | `FACULTY` / self, `BOTANY` | `UAF-0017` — Associate Professor — BOTANY / SCI | — |
| 36 | `uaf.auditor` | `auditor@uaf.test` | UAF Auditor | no | `AUDITOR` / university, `MONITORING-EVAL` | `UAF-0018` — Administrative Officer — Monitoring & Evaluation | — |
| 37 | `uaf.grievance` | `grievance@uaf.test` | UAF Grievance Committee Member | no | `GRIEVANCE` / university, `CS` | `UAF-0019` — Professor — CS / SCI | — |

## Role notes

- `FACULTY` in the access-role column means employee self-service access. It does not mean the person is teaching faculty; for example, the Treasurer and Controller use it only because no dedicated finance/examination module access exists yet.
- `ORIC` is an access permission. The person who is actually Director ORIC is determined by the active `ORIC_HEAD` authority assignment, currently `oric.director@uaf.test`.
- The ORIC Director is substantively a Professor in Computer Science, which correctly models a senior professor holding Director ORIC as an additional charge.
- ORIC wing users are non-teaching office staff and therefore do not enter HEC faculty-reporting populations.
- `admin@uaf.test` is a university-level `ADMIN` application account and linked employee record. It is deliberately **not** Django staff and has no `/sysadmin` access.
- `/sysadmin` is restricted to active tenant-less Django superusers who also hold `PLATFORM_ADMIN`; currently that is only `owner@test.dev`.
- The retired `north-test` tenant was fully erased: tenant row, operational data, tenant audit entries, the related platform impersonation audit entry, and all orphaned media artifacts. No `north-test` rows remain.
- Test media isolation is enabled so future backend test runs do not recreate stray files in `media/`.

## Reprovisioning

The UAF tenant and this user set can be recreated or repaired idempotently with:

```bash
docker compose exec api python manage.py seed_uaf_demo
```

The seed command resets the fabricated UAF test-user passwords to `Test@12345` and ensures the UAF hierarchy, SAR workflow, SAR cycle, roles, employee records, and authority assignments exist.
