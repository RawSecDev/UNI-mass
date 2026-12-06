"""Reversible CSV import pipeline for high-volume datapool registers."""
import csv
import io
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from apps.org.models import AcademicProgram
from apps.people.models import Employee


IMPORTERS = {
    "oric.Publication": {
        "required": ["employee_p_no", "title", "year"],
        "fields": ["title", "journal", "doi", "year", "impact_factor", "issn", "volume", "issue", "pages", "publisher"],
    },
    "oric.TeachingAssignment": {
        "required": ["employee_p_no", "course_code", "course_title", "term", "year"],
        "fields": ["course_code", "course_title", "program", "level", "section", "term", "year", "credit_hours", "weekly_contact_hours", "practical_hours", "enrollment"],
    },
    "org.ProgramEnrollment": {
        "required": ["program_code", "year", "term"],
        "fields": ["year", "term", "enrolled", "passed_out", "male", "female", "phd_enrolled", "ms_enrolled"],
    },
}


def _decimal_or_int(value):
    if value in (None, ""):
        return value
    try:
        number = Decimal(str(value))
        return int(number) if number == number.to_integral_value() else number
    except Exception:
        return value


def parse_rows(batch):
    raw = batch.file.open("rb").read().decode("utf-8-sig")
    return list(csv.DictReader(io.StringIO(raw)))


def validate_row(model_label, row, tenant, line):
    spec = IMPORTERS[model_label]
    missing = [key for key in spec["required"] if not (row.get(key) or "").strip()]
    if missing:
        return None, {"line": line, "error": "missing required: " + ", ".join(missing)}
    data = {}
    for key in spec["fields"]:
        if key in row and row[key] != "":
            data[key] = _decimal_or_int(row[key].strip())
    if "employee_p_no" in row:
        emp = Employee.all_objects.filter(tenant=tenant, p_no=row["employee_p_no"].strip()).first()
        if not emp:
            return None, {"line": line, "error": f"unknown employee_p_no {row['employee_p_no']}"}
        data["employee"] = emp
    if "program_code" in row:
        program = AcademicProgram.all_objects.filter(tenant=tenant, code=row["program_code"].strip()).first()
        if not program:
            return None, {"line": line, "error": f"unknown program_code {row['program_code']}"}
        data["program"] = program
    return data, None


def validate_import_batch(batch):
    from django.apps import apps
    model_label = batch.dataset.base_model
    if model_label not in IMPORTERS:
        batch.status = "FAILED"
        batch.errors = [{"error": f"No importer is configured for {model_label}"}]
        batch.save(update_fields=["status", "errors"])
        return batch
    rows = parse_rows(batch)
    valid, errors = [], []
    for line, row in enumerate(rows, 2):
        data, error = validate_row(model_label, row, batch.tenant, line)
        if error:
            errors.append(error)
        else:
            valid.append(data)
    batch.rows_total = len(rows)
    batch.rows_valid = len(valid)
    batch.errors = errors
    batch.status = "VALIDATED" if rows and not errors else "FAILED"
    batch.save(update_fields=["rows_total", "rows_valid", "errors", "status"])
    return batch


def commit_import_batch(batch):
    if batch.status != "VALIDATED":
        raise ValueError("Import batch must validate cleanly before commit.")
    from django.apps import apps
    model = apps.get_model(batch.dataset.base_model)
    rows = parse_rows(batch)
    valid = []
    for line, row in enumerate(rows, 2):
        data, error = validate_row(batch.dataset.base_model, row, batch.tenant, line)
        if error:
            raise ValueError(f"Batch no longer validates at line {line}: {error['error']}")
        data["tenant"] = batch.tenant
        if model._meta.app_label == "oric":
            data["source"] = "IMPORT"
            data["source_ref"] = str(batch.pk)
        valid.append(data)
    created_ids = []
    with transaction.atomic():
        for data in valid:
            obj = model.all_objects.create(**data)
            created_ids.append(str(obj.pk))
        batch.created_ids = created_ids
        batch.committed_count = len(created_ids)
        batch.committed_at = timezone.now()
        batch.status = "COMMITTED"
        batch.save(update_fields=["created_ids", "committed_count", "committed_at", "status"])
    return batch
