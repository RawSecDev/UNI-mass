"""SAR scoring engine — pure functions over template + values + context.

score_sar(sar) -> breakdown dict. All weights/caps/rules come from the
FormParameter/FormSection config (template2026 seed), never hard-coded.
"""
from decimal import Decimal

from django.apps import apps as dj_apps

from apps.forms.models import FormParameter, FormSection

D = lambda x: Decimal(str(x)) if x is not None else Decimal("0")


# ---------- activity resolution (prefill + scoring share this) ----------

def resolve_activity(employee, spec, year=None):
    """Return queryset of the employee's records matching a source_spec."""
    model_name = spec.get("model")
    model = None
    for app_label in ("oric", "org", "people"):
        try:
            model = dj_apps.get_model(app_label, model_name)
            break
        except LookupError:
            continue
    if not model:
        return []
    qs = model.objects.all()
    if hasattr(model, "employee"):
        qs = qs.filter(employee=employee)
    elif hasattr(model, "user"):
        qs = qs.filter(user=employee.user)
    # verification gate: only VERIFIED rows count for ACTIVITY sources
    if hasattr(model, "status"):
        qs = qs.filter(status="VERIFIED")
    if year and any(f.name == "year" for f in model._meta.fields):
        qs = qs.filter(year=year)
    _SPECIAL = {"model", "min_turnover", "if_min", "if_max", "hec_only", "position",
                "min_days", "max_days", "post_kind", "dept_level"}
    for key in ("level", "role", "certified", "is_main_filer", "international",
                "student_published_article", "kind", "produced", "tier", "oric_screened"):
        if key in spec:
            qs = qs.filter(**{key: spec[key]})
    # B3 — comprehensive-exam gate: PhD/MS "produced" counts only when the
    # student actually passed comprehensive/defense. Rows without deep data
    # (legacy) are grandfathered; once deep data exists the gate enforces.
    if spec.get("produced") and model.__name__ == "Supervision":
        from django.db.models import Q
        shallow = Q(comprehensive_date__isnull=True, defense_date__isnull=True, stage__in=["", "SYNOPSIS"])
        gate = Q(comprehensive_date__isnull=False) | Q(defense_date__isnull=False) | Q(stage__in=["DEFENSE", "COMPLETED"])
        qs = qs.filter(shallow | gate)
    if "min_turnover" in spec:
        qs = qs.filter(turnover_million__gte=spec["min_turnover"])
    if "if_min" in spec:
        qs = qs.filter(impact_factor__gte=spec["if_min"])
    if "if_max" in spec:
        qs = qs.filter(impact_factor__lt=spec["if_max"])
    if spec.get("hec_only"):
        qs = qs.filter(hec_recognized=True, impact_factor__isnull=True)
    if spec.get("position") == "lead":
        qs = qs.filter(author_position__in=["first", "second", "corresponding", "lead"])
    elif spec.get("position") == "co":
        qs = qs.filter(author_position__in=["co", "co_author"])
    if "min_days" in spec:
        qs = qs.filter(days__gte=spec["min_days"])
    if "max_days" in spec:
        qs = qs.filter(days__lte=spec["max_days"])
    if "post_kind" in spec:
        pk = spec["post_kind"]
        qs = qs.filter(post__kind__in=pk if isinstance(pk, list) else [pk])
    if spec.get("dept_level") is not None and "dept_level" in spec:
        qs = qs.filter(dept_level=spec["dept_level"])
    return qs


# ---------- parameter scoring ----------

def score_parameter(param, value, context):
    """Return claimed score for one parameter, caps applied."""
    w = D(param.weight)
    rule = param.rule or {}
    n = D(value.get("number") if value else 0)
    amt = D(value.get("amount_million") if value else 0)

    if rule.get("formula") == "ratio":
        divisor = D(context.get(rule.get("divisor_param")))
        score = D("0") if divisor <= 0 else min(n / divisor, D(1)) * w
    elif rule.get("pen_picture"):
        score = n  # authority-written marks are direct, weight=0
    elif param.field_type == "MONEY_MILLION":
        score = w * amt
    else:
        score = w * n

    cap = rule.get("cap_score") or param.cap
    if cap is not None:
        score = min(score, D(cap))

    # A2 FYP: cap extends to 10 when supervisor has <4 postgrad students
    if rule.get("when") == "fewer_than_4_postgrad" and context.get("postgrad_count", 99) < 4:
        score = min(score, D(rule.get("extended_cap", cap or 999)))

    return score.quantize(D("0.01"))


def postgrad_count(employee):
    Sup = dj_apps.get_model("oric", "Supervision")
    return Sup.objects.filter(
        employee=employee, level__in=["PHD", "MS"], produced=False, status="VERIFIED"
    ).count()


def org_is_mathstat(employee, section_rule):
    codes = set((section_rule or {}).get("alt_max_org_codes", []))
    return employee.org_unit_id and employee.org_unit.code in codes


# ---------- whole-SAR scoring ----------

def score_sar(sar):
    values = {str(v.parameter_id): v for v in sar.values.select_related("parameter")}
    params = (
        FormParameter.objects.filter(section__template=sar.cycle.template)
        .select_related("section")
    )
    sections = {
        s.key: s for s in FormSection.objects.filter(template=sar.cycle.template)
    }

    # context for formula rules
    context = {"postgrad_count": postgrad_count(sar.employee)}
    divisor_param = next(
        (p for p in params if (p.rule or {}).get("formula") == "ratio"), None
    )
    if divisor_param:
        div = next(
            (v for v in values.values()
             if v.parameter.key == divisor_param.rule["divisor_param"]), None)
        if div:
            context[divisor_param.rule["divisor_param"]] = div.number

    breakdown = {"sections": {}, "params": {}, "grand": None}
    for p in params:
        v = values.get(str(p.id))
        raw = {
            "number": v.number if v else None,
            "amount_million": v.amount_million if v else None,
        }
        claimed = score_parameter(p, raw, context)
        breakdown["params"][p.key] = {
            "claimed": float(claimed),
            "verified": float(v.verified_score) if v and v.verified_score is not None else None,
            "section": p.section.key,
        }
        sec = breakdown["sections"].setdefault(p.section.key, {"claimed": D("0"), "max": None})
        sec["claimed"] += claimed

    total = D("0")
    for key, sec in sections.items():
        s_rule = sec.rule or {}
        max_marks = (
            s_rule.get("alt_max")
            if org_is_mathstat(sar.employee, s_rule)
            else sec.max_marks
        )
        entry = breakdown["sections"].setdefault(key, {"claimed": D("0")})
        entry["claimed"] = float(min(entry["claimed"], D(max_marks or 0)))
        entry["max"] = float(max_marks or 0)
        total += D(str(entry["claimed"]))

    breakdown["grand"] = float(total)
    return breakdown


# ---------- outcome resolution ----------

def resolve_outcome(sar, grand, pen_total):
    """Grade band + increment/appreciation/extra flags + G≥5 gate."""
    emp = sar.employee
    bands = [
        b for b in sar.cycle.template.grade_bands.all()
        if emp.designation in (b.applies_to_designations or [])
    ]
    grade = next(
        (b.label for b in bands if b.min_pct <= grand <= b.max_pct), None
    )
    rules = sar.cycle.template.increment_rules.filter(
        appointment_type=emp.appointment_type, designation=emp.designation
    )
    year_on = current_designation_year(emp)
    rule = next(
        (r for r in rules
         if (r.year_min is None or r.year_min <= year_on)
         and (r.year_max is None or year_on <= r.year_max)),
        None,
    )
    g_ok = pen_total is not None and D(pen_total) >= 5  # "Good" minimum
    return {
        "grade_label": grade or "",
        "increment_eligible": bool(rule and grand >= D(rule.increment_threshold) and g_ok),
        "appreciation_letter": bool(rule and rule.appreciation_threshold and grand >= D(rule.appreciation_threshold)),
        "extra_increment": bool(rule and rule.extra_increment_threshold and grand >= D(rule.extra_increment_threshold)),
    }


def current_designation_year(employee):
    h = employee.designation_history.order_by("-from_date").first()
    if not h:
        return 1
    from django.utils import timezone
    years = (timezone.now().date() - h.from_date).days // 365 + 1
    return max(1, years)


# ---------- prefill ----------

def prefill_sar(sar):
    """Pull VERIFIED activities into SARValue rows. Idempotent."""
    from .models import SARValue

    created, updated = 0, 0
    params = FormParameter.objects.filter(
        section__template=sar.cycle.template, data_source="ACTIVITY"
    ).select_related("section")
    year = sar.cycle.period_to.year
    existing = {v.parameter_id: v for v in sar.values.all()}

    for p in params:
        qs = resolve_activity(sar.employee, p.source_spec or {}, year=year)
        rows = [{"id": str(r.pk), "title": str(r)} for r in qs]
        number = len(rows)
        amount = (
            sum(D(getattr(r, "amount_million", 0)) for r in qs)
            if p.field_type == "MONEY_MILLION" else None
        )
        if number == 0 and not rows:
            continue
        v = existing.get(p.id)
        if v and v.source == "MANUAL":
            continue  # merge, never clobber values the faculty typed themselves
        defaults = {"number": number, "amount_million": amount,
                    "rows": rows, "source": "PREFILLED"}
        if v:
            for k, val in defaults.items():
                setattr(v, k, val)
            v.save(update_fields=[*defaults, "updated_at"])
            updated += 1
        else:
            SARValue.objects.create(sar=sar, parameter=p, **defaults)
            created += 1
    return {"created": created, "updated": updated}
