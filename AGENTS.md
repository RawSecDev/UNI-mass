# Agent notes — UNI-MASS

Custom build. **No Frappe.** Backend: Django 6 + DRF (`backend/`, port 8001 — 8000 hosts the old Frappe bench). Frontend: Next.js (`frontend/`, port 3000).

## Commands
- Backend env: `cd backend && uv venv .venv && uv pip install -p .venv -r requirements.txt` (use `uv`, no system pip)
- Migrate: `.venv/bin/python manage.py migrate` (SQLite default; `DATABASE_URL` overrides to Postgres)
- Demo data: `.venv/bin/python manage.py seed_demo` (fabricated only — **never** real personal data)
- SAR template: `.venv/bin/python manage.py seed_sar2026` (idempotent rebuild of the 2026 proforma)
- UAF demo tenant/users: `.venv/bin/python manage.py seed_uaf_demo` inside the API environment (idempotent; resets fabricated UAF test passwords)
- UAF hierarchy: `.venv/bin/python manage.py seed_uaf_hierarchy --tenant north-test` (idempotent official faculties/institutes/departments seed)
- Engine tests: `.venv/bin/python manage.py test apps.sar`
- Run API: `.venv/bin/python manage.py runserver 8001`
- Frontend: `cd frontend && npm install && npm run dev`
- Frontend UI/component tests: `cd frontend && npm run test`
- Frontend typecheck: `cd frontend && npm run typecheck`
- Lint: `uvx ruff check backend` / `cd frontend && npm run lint`
- Django version resolved: 6.1.x on Python 3.14.

## Rules
- Theme: reuse `--um-*` CSS tokens in `frontend/app/globals.css` (ported from portal.css). Dark is default; `data-um-theme="dark|light"` + localStorage `unimass_theme`.
- Sensitive fields (CNIC, NTN, bank) — mask in list serializers; never log; encrypt at rest before production.
- Evidence files are private only — authorization-checked endpoints, never public `/media/` links.
- Audit: `apps.audit.AuditEntry` is append-only and hash-chained — never update/delete rows.
- `/sysadmin` is platform-owner-only: active tenant-less superuser with `PLATFORM_ADMIN`. Never grant tenant users Django staff/superuser flags; university administration uses role-based `is_tenant_admin` permissions.
- Backend tests use isolated media storage (`apps.core.testrunner.IsolatedMediaTestRunner`); test artifacts must not accumulate in `media/`.
- Scoring rules for SAR belong in config tables (GradeBand, IncrementRule, FormParameter), not constants in code.
- Demo user guide: root `users.md` is the tester-facing inventory; keep `backend/docs/user-guide.md` byte-identical because `/api/v1/user-guide/` serves that bundled copy. The `/user-guide` page is restricted to platform owner and tenant `ADMIN` only.
- Secrets in `.env` only; `.env` is gitignored.
