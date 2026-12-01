# UNI-MASS — Demo User Accounts

**App**: https://uni-mass.vercel.app · **API/Admin**: https://unimass-api.vercel.app
All data is fabricated. Never enter real CNICs, emails, or personal data.
#
https://unimass-api.vercel.app/admin/

## Accounts

| # | Email (login) | Username | Password | Role | P.No | Person / Scope |
|---|---|---|---|---|---|---|
| 1 | `admin@demo.edu` | `admin` | `admin123` | **Superuser + Admin** | — | Everything incl. `/admin/` panel |
| 2 | `fac1@demo.edu` | `faculty1` | `demo1234` | Faculty | D-0001 | Dr. Demo Faculty — Dept. of Demo Sciences. SAR **DRAFT**, ORIC records in every status |
| 3 | `fac2@demo.edu` | `fac2` | `demo1234` | Faculty | D-0002 | Dr. Amina Raza — Demo Sciences. SAR **SUBMITTED** (sitting on hod's desk) |
| 4 | `fac3@demo.edu` | `fac3` | `demo1234` | Faculty | D-0003 | Dr. Bilal Khan — Demo Sciences. SAR **LOCKED** (full chain completed in audit) |
| 5 | `fac4@demo.edu` | `fac4` | `demo1234` | Faculty | D-0004 | Dr. Sara Ahmed — **Dept. of Applied Math** (different dept → hod can't see her) |
| 6 | `hod@demo.edu` | `hod` | `demo1234` | HoD | — | Chairperson, Dept. of Demo Sciences. Inbox has fac2's SAR. Directory: 3 members |
| 7 | `hod2@demo.edu` | `hod2` | `demo1234` | HoD | — | Chairperson, Dept. of Applied Math. Directory: only fac4. Blocked from dept-DS tasks (404) |
| 8 | `dean@demo.edu` | `dean` | `demo1234` | Dean | — | Faculty of Sciences. G2 stage after HoD forwards. Directory: all 4 |
| 9 | `vc@demo.edu` | `vc` | `demo1234` | Vice Chancellor | — | Final stage — approves + locks. Directory: all 4 |
| 10 | `oric@demo.edu` | `oric` | `demo1234` | ORIC Officer | — | Verify research records (publications, grants…). Directory: all 4 |

**All employee CNICs**: `00000-0000000-0` (fabricated). All employees are **already claimed** — `/claim` rejects them (correct behavior).

## Login with

Use the **Email** column on the sign-in page (`username` also works).

## Suggested test run

1. `fac1@demo.edu` → fill a SAR value → **Submit** → disappears from your drafts
2. `hod@demo.edu` → **My Pending** → verify/score/forward → `dean@demo.edu` → same → `vc@demo.edu` → approve → SAR **LOCKED**
3. Jurisdictions: log in `hod` → Directory shows 3; `hod2` → only 1; search for "Sara" as `hod` → 0 results
4. `oric@demo.edu` → verify fac1's pending publication/grant claims

## Create more users (admin — no code needed)

Click **API Admin** in the nav bar (admin/registrar only) → goes to https://uni-mass.vercel.app/sysadmin/ — Django admin inside the app domain. Log in with **email** `admin@demo.edu` / `admin123` (login field wants email, not username). The direct URL https://unimass-api.vercel.app/admin/ also works.

### Option A — create a user directly (fastest, always works)

1. **Users → Add** → username + password → Save → then set email/first name + **User roles** (FACULTY scope SELF for plain faculty)
2. **Employees → Add** → set **User** to the new user, plus `P.No`, `full_name`, `cnic`, `org_unit`, `faculty`, `designation`, `official_email`
3. Done — they can log in immediately (no OTP needed)

### Option B — create an "unclaimed" employee (test the real claim flow)

1. **Employees → Add** → fill `P.No` (e.g. `D-0100`), `full_name`, `cnic` (e.g. `11111-1111111-1`), `org_unit`/`faculty`, `official_email` — **leave `User` EMPTY**
2. That person goes to https://uni-mass.vercel.app/claim → enters the same `P.No` + `CNIC` + their email → **Send verification code**
3. **⚠ Caveat on the deployed demo**: no SMTP is configured, so the OTP email isn't actually delivered (code is generated but `send_mail` runs `fail_silently`). To see the OTP: ask me, or run locally and check the api logs (`docker compose logs api`). To make claim fully work on the deployed site, I can wire a free email service (Resend/Brevo).

### Option C — full authority user (HoD/Dean-style)

In admin: create User + **User role** (e.g. HOD, scope DEPARTMENT, pick org_unit) + **Authority assignment** (pick the dept's `Chairperson` post, start date). Jurisdiction then works automatically.

## API quick test

```bash
curl -X POST https://unimass-api.vercel.app/api/v1/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"email":"fac1@demo.edu","password":"demo1234"}'
```

## Demo quirks to expect

- First request after ~15 min idle can take a few seconds (free-tier cold start — Vercel + Neon both sleep)
- **SAR PDF export** button errors on the deployed version (needs system libs only present in local Docker)
- Workflow = real engine — once a SAR is LOCKED it can't be re-edited (use a different faculty account)
