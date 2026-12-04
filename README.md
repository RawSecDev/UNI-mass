# UNI-MASS

**University Management, Appraisal & Services Suite** — fully custom build (no Frappe).

Stack: **Django 6 + DRF + PostgreSQL** (backend) · **Next.js + React + Geist/UNI-MASS design system** (frontend) · Redis + Celery · Docker Compose.

## Quick start (dev, no Docker needed)

```bash
# backend (port 8001 — 8000 is the old Frappe bench)
cd backend
uv venv .venv && uv pip install -p .venv -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_demo     # fabricated demo data only
.venv/bin/python manage.py runserver 8001

# frontend
cd ../frontend
npm install
npm run dev                              # http://localhost:3000
```

Demo logins (all fabricated): `admin@demo.edu/admin123` · `fac1@demo.edu`, `hod@demo.edu`, `dean@demo.edu`, `vc@demo.edu`, `oric@demo.edu` (password `demo1234`).

## Full stack (Docker)

```bash
cp .env.example .env
docker compose up --build
```

## Layout

```
backend/   Django project — config/ + apps/ (accounts, org, people, evidence,
           audit, workflow, forms, sar, oric, notifications)
frontend/  Next.js App Router — UNI-MASS design system (dark/light themes)
media/     private evidence storage (never public URLs)
PLAN_V2_CUSTOM.md  ← the build plan this repo implements
```


## Verification & production hardening

- Backend full suite: `cd backend && .venv/bin/python manage.py test` (tenant isolation, SAR, workflow, reports, evidence)
- Frontend component tests: `cd frontend && npm run test`
- Frontend typecheck/build: `npm run typecheck && npm run build`
- CI runs backend checks/tests plus frontend typecheck/component tests/build.

Production deployments must set `DEBUG=0`, an explicit `SECRET_KEY`, and explicit `ALLOWED_HOSTS`; the backend refuses unsafe production defaults. For PostgreSQL defense-in-depth, run `python manage.py enable_tenant_rls` after migrations, using separate migration/runtime database roles. The runtime role must not be a superuser or `BYPASSRLS`; table ownership/force-RLS details are operator responsibilities described by the command output.

## API

- `GET /health/` — liveness
- `POST /api/v1/auth/token/` · `…/refresh/` — JWT
- `POST /api/v1/accounts/claim/start|verify/` — claim-based signup (P.No + CNIC → OTP)
- `/api/v1/org/*` — campuses, faculties, units, posts, assignments
- `/api/v1/people/employees/` — profiles (+`/me/`)
- `/api/v1/workflow/inbox/` — "My Pending" (+`{id}/act/`)
- `/api/v1/sar/sars/` · `/api/v1/sar/cycles/` · `/api/v1/sar/templates/` — SAR lifecycle
  - `POST sars/{id}/save_values/` — bulk-autosave claimed values
  - `POST sars/{id}/prefill/` — pull VERIFIED activities into values
  - `GET  sars/{id}/score/` — engine breakdown + outcome (grade/increment)
  - `POST sars/{id}/pen_picture/` — authority-written G1/G2/G3
  - `POST sars/{id}/submit/` — lock + route into workflow chain
- `/api/docs/` — OpenAPI/Swagger
- `/admin/` — Django admin (config data)

## SAR-2026 engine

`backend/apps/sar/template2026.py` encodes the whole UAF proforma (7 categories,
80 parameters, weights/caps/roles), loaded via `manage.py seed_sar2026`.
`engine.py` scores claimed/verified marks, applies caps and the Math & Stat
variant, resolves grade bands + increment thresholds, and prefills from
verified ORIC records. Tests: `.venv/bin/python manage.py test apps.sar` (9 tests).
