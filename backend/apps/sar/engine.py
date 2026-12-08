"""SAR scoring engine — pure functions over template + values + context.

score_sar(sar) -> breakdown dict. Weights, caps and proforma rules come from
FormParameter/FormSection config; this module only interprets that config.
"""
from decimal import Decimal

from django.apps import apps as dj_apps
from django.db.models import Q

from apps.forms.models import FormParameter, FormSection

D = lambda x: Decimal(str(x)) if x is not None else Decimal("0")


def _as_date(value):
    """Django model fields assigned as strings stay strings until refresh."""
    import datetime as _dt
    if isinstance(value, _dt.datetime):
        return value.date()
    if isinstance(value, _dt.date):
        return value
    if isinstance(value, str):
        return _dt.date.fromisoformat(value[:10])
    return value


# ---------- activity resolution (prefill + scoring share this) ----------

def _nonempty(qs, field):
    return qs.filter(**{f"{field}__isnull": False}).exclude(**{field: ""})


def resolve_activity(employee, spec, year=None):
    """Return the employee's verified records matching a template source_spec.

    The spec language is deliberately data-driven (seeded in template2026):
    proforma gates — comprehensive exam, linked ISSN article, identifiers,
    evidence, duration, speaker-derived scope — are enforced here, before a
    row can produce marks.
    """
    model = None
    for app_label in ("oric", "org", "people"):
        try:
            model = dj_apps.get_model(app_label, spec.get("model", ""))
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
    if hasattr(model, "status"):
        qs = qs.filter(status="VERIFIED")
    field_names = {f.name for f in model._meta.fields}
    if year and "year" in field_names:
        qs = qs.filter(year=year)
    elif year and "date" in field_names:
        qs = qs.filter(date__year=year)

    # Direct equality filters whitelisted by the template language.
    for key in (
        "level", "role", "certified", "is_main_filer", "international", "national",
        "student_published_article", "kind", "produced", "tier", "oric_screened",
        "pub_type", "foreign_publisher",
    ):
        if key in spec:
            # registers are user-entered; role/kind vocabulary is case-insensitive
            lookup = f"{key}__iexact" if key in ("role", "kind") else key
            qs = qs.filter(**{lookup: spec[key]})

    # Category D: an ISSN article already claimed for MS supervision can never
    # be claimed again as a publication (proforma note under A2).
    if model.__name__ == "Publication":
        qs = qs.filter(claimed_in_a2=False)

    # Supervision gates. These are strict by design: a shallow row without the
    # date/stage proving the gate is unverifiable and therefore cannot count.
    if model.__name__ == "Supervision":
        if spec.get("comprehensive_required"):
            qs = qs.filter(
                Q(comprehensive_date__isnull=False)
                | Q(stage__in=["COMPREHENSIVE", "WRITING", "DEFENSE", "COMPLETED"])
            )
        if spec.get("produced_gate"):
            qs = qs.filter(
                Q(defense_date__isnull=False)
                | Q(stage__in=["DEFENSE", "COMPLETED"])
            )
        if spec.get("student_article_required"):
            qs = qs.filter(
                student_article__isnull=False,
                student_article__status="VERIFIED",
            ).exclude(student_article__issn="")

    # Numeric/threshold filters.
    if "min_turnover" in spec:
        qs = qs.filter(turnover_million__gte=spec["min_turnover"])
    if "min_amount" in spec:
        qs = qs.filter(amount_million__gte=spec["min_amount"])
    if "if_min" in spec:
        qs = qs.filter(impact_factor__gte=spec["if_min"])
    if "if_max" in spec:
        qs = qs.filter(impact_factor__lt=spec["if_max"])
    if "min_days" in spec:
        qs = qs.filter(days__gte=spec["min_days"])
    if "max_days" in spec:
        qs = qs.filter(days__lte=spec["max_days"])
    if "min_months" in spec:
        qs = qs.filter(months__gte=spec["min_months"])
    if "status_year_in" in spec:
        qs = qs.filter(status_year__in=spec["status_year_in"])

    # Position bands used throughout Category D.
    if spec.get("position") == "lead":
        qs = qs.filter(author_position__in=["first", "second", "corresponding", "lead"])
    elif spec.get("position") == "co":
        qs = qs.filter(author_position__in=["co", "co_author"])

    if spec.get("hec_only"):
        qs = qs.filter(hec_recognized=True, impact_factor__isnull=True)
    if "post_kind" in spec:
        pk = spec["post_kind"]
        qs = qs.filter(post__kind__in=pk if isinstance(pk, list) else [pk])
    if "dept_level" in spec:
        qs = qs.filter(dept_level=spec["dept_level"])

    # Proof requirements: identifiers, approval references and evidence are
    # scoring gates. Rows may exist in the pool without them, but cannot count.
    for field in spec.get("require_fields", []):
        qs = qs.filter(**{field: True})
    for field in spec.get("require_nonempty", []):
        qs = _nonempty(qs, field)
    if spec.get("require_any_nonempty"):
        q = Q()
        for field in spec["require_any_nonempty"]:
            q |= Q(**{f"{field}__isnull": False}) & ~Q(**{field: ""})
        qs = qs.filter(q)
    if spec.get("require_record_evidence"):
        qs = _nonempty(qs, "evidence_url")

    rows = list(qs)
    if "kind_in" in spec:
        kinds = {str(x).lower() for x in spec["kind_in"]}
        rows = [r for r in rows if (getattr(r, "kind", "") or "").lower() in kinds]
    # "Overlapping marks cannot be claimed" across PI/Co-PI rows for the same
    # person: when a PI row exists for a grant number, sibling Co-PI rows for
    # that grant cannot also produce marks.
    if model.__name__ == "ResearchGrant" and spec.get("role") == "CO_PI":
        pi_grants = set(
            model.objects.filter(
                employee=employee, status="VERIFIED", role="PI",
            ).exclude(grant_number="").values_list("grant_number", flat=True)
        )
        rows = [r for r in rows if not r.grant_number or r.grant_number not in pi_grants]
    # duplicate filings of the same grant number collapse to one claim.
    # Blank numbers are not deduped.
    if spec.get("dedupe_field"):
        field = spec["dedupe_field"]
        seen, unique = set(), []
        for row in rows:
            key = getattr(row, field, None)
            if key and key in seen:
                continue
            if key:
                seen.add(key)
            unique.append(row)
        rows = unique
    return rows


# ---------- parameter scoring ----------

def postgrad_count(employee):
    Sup = dj_apps.get_model("oric", "Supervision")
    return Sup.objects.filter(
        employee=employee, level__in=["PHD", "MS"], produced=False, status="VERIFIED"
    ).count()


def fyp_context(employee, year):
    """Context for the proforma's alternate FYP weight formula.

    If <2 postgraduate students are under supervision, or no MS/PhD teaching
    exists in the department that year, weight per FYP becomes:
    (teachers in department / BS students in class) × 15.
    "Students in class" is operationalized as the largest verified BS class
    enrollment in the department — the least-wrong class-size proxy available
    in the datapool.
    """
    Sup = dj_apps.get_model("oric", "Supervision")
    Teaching = dj_apps.get_model("oric", "TeachingAssignment")
    Employee = dj_apps.get_model("people", "Employee")

    ongoing_pg = postgrad_count(employee)
    dept_q = {}
    if employee.org_unit_id:
        dept_q["employee__org_unit_id"] = employee.org_unit_id
    postgrad_program = Teaching.objects.filter(
        status="VERIFIED", year=year, level__in=["MS", "PHD"], **dept_q
    ).exists() or Sup.objects.filter(
        status="VERIFIED", year=year, level__in=["MS", "PHD"], **dept_q
    ).exists()
    active = ongoing_pg < 2 or not postgrad_program
    if not active:
        return {"fyp_formula_active": False, "fyp_weight": D(1)}

    from apps.people.models import ACADEMIC_DESIGNATIONS
    teachers = Employee.objects.filter(
        is_active=True,
        designation__in=ACADEMIC_DESIGNATIONS,
        org_unit_id=employee.org_unit_id,
    ).count() if employee.org_unit_id else 1
    enrollments = [
        x for x in Teaching.objects.filter(
            status="VERIFIED", year=year, level="BS", **dept_q
        ).values_list("enrollment", flat=True) if x
    ]
    bs_students = max(enrollments) if enrollments else 0
    if not bs_students:
        # The formula needs a verifiable class-size denominator. Missing pool
        # data must not silently unlock the larger formula cap — fall back to
        # the ordinary 1-mark weight and its 5/10 caps.
        return {"fyp_formula_active": False, "fyp_weight": D(1)}
    weight = min(D(15), (D(teachers) / D(bs_students)) * D(15))
    return {
        "fyp_formula_active": True,
        "fyp_weight": weight,
        "fyp_teachers": teachers,
        "fyp_bs_students": bs_students,
    }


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
    elif rule.get("fyp_formula") and context.get("fyp_formula_active"):
        score = D(context.get("fyp_weight", 1)) * n
        if rule.get("formula_cap") is not None:
            score = min(score, D(rule["formula_cap"]))
    elif param.field_type == "MONEY_MILLION":
        score = w * amt
    else:
        score = w * n

    cap = rule.get("cap_score") or param.cap
    if cap is not None and not (rule.get("fyp_formula") and context.get("fyp_formula_active")):
        score = min(score, D(cap))

    # A2 FYP: cap extends to 10 when supervisor has <4 postgrad students.
    if (
        rule.get("when") == "fewer_than_4_postgrad"
        and context.get("postgrad_count", 99) < 4
        and not context.get("fyp_formula_active")
    ):
        score = min(score, D(rule.get("extended_cap", cap or 999)))

    return score.quantize(D("0.01"))


def org_is_mathstat(employee, section_rule):
    codes = set((section_rule or {}).get("alt_max_org_codes", []))
    return employee.org_unit_id and employee.org_unit.code in codes


# ---------- whole-SAR scoring ----------

def _year1_2_early_career(employee, as_of=None):
    return (
        employee.designation in ("LECTURER", "ASST_PROF")
        and current_designation_year(employee, as_of=as_of) <= 2
    )


def _proportionate_a_adjustment(sar, breakdown, year):
    """Proforma note: proportionate A1/A2 weighting in year 1–2 SARs where
    teaching or supervision is unavailable to a Lecturer/Assistant Professor.

    Operational rule: when exactly one of the two opportunity channels is absent
    from the verified pool, rescale the available channel to the full Category A
    weight (A1 25 + A2 15 = 40). If both channels exist, ordinary weights apply.
    """
    emp = sar.employee
    if not _year1_2_early_career(emp, as_of=_as_date(sar.cycle.period_to)):
        return

    Teaching = dj_apps.get_model("oric", "TeachingAssignment")
    Sup = dj_apps.get_model("oric", "Supervision")
    teaching_available = Teaching.objects.filter(
        employee=emp, year=year, status="VERIFIED").exists()
    supervision_available = Sup.objects.filter(
        employee=emp, year=year, status="VERIFIED").exists()
    if teaching_available == supervision_available:
        return

    a1_raw = sum(
        D(str(breakdown["params"].get(k, {}).get("claimed", 0)))
        for k, p in breakdown["params"].items()
        if p.get("section") == "A" and k.startswith("a1_")
    )
    a2_raw = sum(
        D(str(breakdown["params"].get(k, {}).get("claimed", 0)))
        for k, p in breakdown["params"].items()
        if p.get("section") == "A" and k.startswith("a2_")
    )
    if teaching_available:
        scaled = min(a1_raw * (D(40) / D(25)), D(40))
        channel = "A1"
    else:
        scaled = min(a2_raw * (D(40) / D(15)), D(40))
        channel = "A2"
    if scaled <= 0:
        return
    entry = breakdown["sections"].setdefault("A", {"claimed": 0.0, "max": 40.0})
    entry["claimed"] = float(scaled)
    entry["proportionate"] = True
    entry["proportionate_channel"] = channel


def score_sar(sar):
    values = {str(v.parameter_id): v for v in sar.values.select_related("parameter")}
    params = (
        FormParameter.objects.filter(section__template=sar.cycle.template)
        .select_related("section")
    )
    sections = {
        s.key: s for s in FormSection.objects.filter(template=sar.cycle.template)
    }
    year = _as_date(sar.cycle.period_to).year

    # context for formula rules
    context = {"postgrad_count": postgrad_count(sar.employee)}
    context.update(fyp_context(sar.employee, year))
    divisor_param = next(
        (p for p in params if (p.rule or {}).get("formula") == "ratio"), None
    )
    if divisor_param:
        div = next(
            (v for v in values.values()
             if v.parameter.key == divisor_param.rule["divisor_param"]), None)
        if div:
            context[divisor_param.rule["divisor_param"]] = div.number

    breakdown = {"sections": {}, "params": {}, "grand": None, "context": {
        "fyp_formula_active": context.get("fyp_formula_active", False),
        "fyp_weight": float(context.get("fyp_weight", 0) or 0),
    }}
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

    _proportionate_a_adjustment(sar, breakdown, year)
    total = sum(D(str(sec.get("claimed", 0))) for sec in breakdown["sections"].values())
    breakdown["grand"] = float(total)
    return breakdown


# ---------- outcome resolution ----------

def resolve_outcome(sar, grand, pen_total):
    """Grade band + increment/appreciation/extra flags + G≥5 gate."""
    emp = sar.employee
    grand = D(grand)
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
    year_on = current_designation_year(emp, as_of=_as_date(sar.cycle.period_to))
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


def current_designation_year(employee, as_of=None):
    """Year on TTS/BPS in current designation — header field + TTS threshold key."""
    from django.utils import timezone
    start = employee.entry_current_designation
    if not start:
        h = employee.designation_history.order_by("-from_date").first()
        start = h.from_date if h else employee.date_of_joining
    if not start:
        return 1
    as_of = as_of or timezone.now().date()
    years = (as_of - start).days // 365 + 1
    return max(1, years)


# ---------- prefill ----------

def _activity_title(row):
    for field in ("title", "course_title", "student_name", "name", "party"):
        value = getattr(row, field, "")
        if value:
            if row._meta.model_name == "teachingassignment":
                return f"{getattr(row, 'course_code', '')} {value}".strip()
            return str(value)
    return str(row)


def prefill_sar(sar):
    """Pull VERIFIED activities into SARValue rows. Idempotent."""
    from .models import SARValue

    created, updated, cleared = 0, 0, 0
    params = FormParameter.objects.filter(
        section__template=sar.cycle.template, data_source="ACTIVITY"
    ).select_related("section")
    year = _as_date(sar.cycle.period_to).year
    existing = {v.parameter_id: v for v in sar.values.all()}

    for p in params:
        spec = p.source_spec or {}
        rows_qs = resolve_activity(sar.employee, spec, year=year)
        rows = [{
            "id": str(r.pk),
            "title": _activity_title(r),
            "evidence_url": getattr(r, "evidence_url", ""),
        } for r in rows_qs]
        if spec.get("aggregate") == "sum" and spec.get("aggregate_field"):
            number = sum(D(getattr(r, spec["aggregate_field"], 0)) for r in rows_qs)
        else:
            number = len(rows_qs)
        amount = (
            sum(D(getattr(r, "amount_million", 0)) for r in rows_qs)
            if p.field_type == "MONEY_MILLION" else None
        )
        v = existing.get(p.id)
        if not rows_qs:
            # a rejected/deleted record must disappear from the report instead
            # of leaving a stale verified-looking claim behind
            if v:
                v.delete()
                cleared += 1
            continue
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
    return {"created": created, "updated": updated, "cleared": cleared}
