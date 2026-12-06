"""Data-quality/readiness evaluation for canonical datapool datasets."""
import hashlib
import json

from django.apps import apps
from django.utils import timezone

from .engine import queryset_for
from .models import QualityIssue, QualityRule


def fingerprint(rule, record_model, record_id, details):
    raw = json.dumps([str(rule.pk), record_model, str(record_id), details], sort_keys=True, default=str)
    return hashlib.sha256(raw.encode()).hexdigest()


def get_attr(obj, path):
    value = obj
    for part in path.split("."):
        value = getattr(value, part, None)
        if value is None:
            return None
    return value


def violations(rule, obj):
    """Return a details dict when obj violates rule, else None."""
    check = rule.check_spec or {}
    kind = check.get("type", "required")
    field = check.get("field", "")
    value = get_attr(obj, field) if field else None
    if kind == "required":
        missing = value in (None, "", [])
        return {"field": field, "problem": "missing"} if missing else None
    if kind == "regex":
        import re
        pattern = check.get("pattern", "")
        bad = value in (None, "") or not re.match(pattern, str(value))
        return {"field": field, "problem": "format", "value": str(value or "")[:80]} if bad else None
    if kind == "range":
        try:
            number = float(value)
        except (TypeError, ValueError):
            return {"field": field, "problem": "not_numeric"}
        lo, hi = check.get("min"), check.get("max")
        if (lo is not None and number < lo) or (hi is not None and number > hi):
            return {"field": field, "problem": "range", "value": number, "min": lo, "max": hi}
        return None
    if kind == "evidence_required":
        evidence = getattr(obj, "evidence_url", "") or getattr(obj, "evidence_file", None)
        needs = getattr(obj, "status", "") in check.get("statuses", ["VERIFIED"])
        return {"problem": "evidence_missing"} if needs and not evidence else None
    if kind == "cross_field":
        other = get_attr(obj, check.get("other", ""))
        if value in (None, "") or other in (None, ""):
            return {"field": field, "other": check.get("other"), "problem": "cross_field_missing"}
    return None


def evaluate_quality_rules(tenant, dataset=None, persist=True):
    """Evaluate active rules for a tenant. Returns summary and issue rows."""
    rules = QualityRule.all_objects.filter(tenant=tenant, active=True).select_related("dataset")
    if dataset is not None:
        rules = rules.filter(dataset=dataset)
    issues = []
    seen = set()
    for rule in rules:
        model = apps.get_model(rule.dataset.base_model)
        for obj in queryset_for(rule.dataset, tenant)[:10000]:
            details = violations(rule, obj)
            if not details:
                continue
            fp = fingerprint(rule, model._meta.label, obj.pk, details)
            seen.add(fp)
            issue = {
                "rule": rule, "record_model": model._meta.label, "record_id": str(obj.pk),
                "fingerprint": fp, "details": details,
            }
            issues.append(issue)
            if persist:
                QualityIssue.all_objects.update_or_create(
                    tenant=tenant, fingerprint=fp,
                    defaults={"rule": rule, "record_model": model._meta.label,
                              "record_id": str(obj.pk), "details": details,
                              "status": "OPEN", "last_seen_at": timezone.now()})
    if persist:
        evaluated_rules = [rule.pk for rule in rules]
        QualityIssue.all_objects.filter(tenant=tenant, status="OPEN", rule_id__in=evaluated_rules).exclude(fingerprint__in=seen).update(status="RESOLVED")
    blockers = sum(1 for x in issues if x["rule"].severity == "BLOCKER")
    warnings = len(issues) - blockers
    total = len(issues)
    readiness = 100 if total == 0 else max(0, round(100 - (blockers * 20 + warnings * 5)))
    return {"issues": len(issues), "blockers": blockers, "warnings": warnings,
            "readiness": readiness, "evaluated_at": timezone.now().isoformat(),
            "rows": issues}
