"""Bulk-import employee master records from CSV (HR upload path).

Usage:
    manage.py import_employees employees.csv [--dry-run]

CSV columns (header required):
    p_no, full_name, designation, appointment_type, bps_grade,
    org_unit_code, faculty_code, date_of_birth, date_of_joining,
    cnic, ntn, vpf_no, ecr_no, official_email, personal_email, cell,
    bank_name, bank_branch, bank_account, is_active

designation/appointment_type must match model choices; org_unit_code and
faculty_code resolve by OrgUnit.code / Faculty.code. Rows upsert on p_no.
"""
import csv
from datetime import datetime

from django.core.management.base import BaseCommand, CommandError

from apps.org.models import Faculty, OrgUnit
from apps.people.models import Employee

COLUMNS = [
    "p_no", "full_name", "designation", "appointment_type", "bps_grade",
    "org_unit_code", "faculty_code", "date_of_birth", "date_of_joining",
    "cnic", "ntn", "vpf_no", "ecr_no", "official_email", "personal_email",
    "cell", "bank_name", "bank_branch", "bank_account", "is_active",
]
DATE_FIELDS = ("date_of_birth", "date_of_joining")


def _date(v):
    v = (v or "").strip()
    if not v:
        return None
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(v, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"bad date {v!r}")


class Command(BaseCommand):
    help = "Import employee master records from CSV (upsert on p_no)."

    def add_arguments(self, parser):
        parser.add_argument("csv_path")
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **opts):
        rows = list(csv.DictReader(open(opts["csv_path"], newline="", encoding="utf-8-sig")))
        if not rows:
            raise CommandError("Empty CSV.")
        missing = [c for c in ("p_no", "full_name") if c not in rows[0]]
        if missing:
            raise CommandError(f"Missing required columns: {missing}")

        orgs = {o.code: o for o in OrgUnit.objects.all()}
        facs = {f.code: f for f in Faculty.objects.all()}
        created = updated = errors = 0
        for i, row in enumerate(rows, start=2):
            p_no = (row.get("p_no") or "").strip()
            if not p_no:
                continue
            try:
                data = {
                    "full_name": (row.get("full_name") or "").strip(),
                    "designation": (row.get("designation") or "OTHER_STAFF").strip().upper(),
                    "appointment_type": (row.get("appointment_type") or "BPS_REGULAR").strip().upper(),
                    "bps_grade": int(row["bps_grade"]) if row.get("bps_grade", "").strip() else None,
                    "org_unit": orgs.get((row.get("org_unit_code") or "").strip()),
                    "faculty": facs.get((row.get("faculty_code") or "").strip()),
                    "date_of_birth": _date(row.get("date_of_birth")),
                    "date_of_joining": _date(row.get("date_of_joining")),
                    "cnic": (row.get("cnic") or "").strip(),
                    "ntn": (row.get("ntn") or "").strip(),
                    "vpf_no": (row.get("vpf_no") or "").strip(),
                    "ecr_no": (row.get("ecr_no") or "").strip(),
                    "official_email": (row.get("official_email") or "").strip(),
                    "personal_email": (row.get("personal_email") or "").strip(),
                    "cell": (row.get("cell") or "").strip(),
                    "bank_name": (row.get("bank_name") or "").strip(),
                    "bank_branch": (row.get("bank_branch") or "").strip(),
                    "bank_account": (row.get("bank_account") or "").strip(),
                    "is_active": (row.get("is_active") or "1").strip() not in ("0", "no", "false"),
                }
            except (ValueError, KeyError) as e:
                self.stderr.write(f"row {i} ({p_no}): {e}")
                errors += 1
                continue
            if opts["dry_run"]:
                self.stdout.write(f"row {i}: would upsert {p_no} · {data['full_name']}")
                continue
            _, is_new = Employee.objects.update_or_create(p_no=p_no, defaults=data)
            created += is_new
            updated += not is_new
        self.stdout.write(self.style.SUCCESS(
            f"{'DRY-RUN ' if opts['dry_run'] else ''}created={created} updated={updated} errors={errors}"))
