"""Encode the SAR-2026 proforma as live template data + grade/increment rules."""
from django.core.management.base import BaseCommand

from apps.forms.models import FormParameter, FormSection, FormTemplate
from apps.sar.models import GradeBand, IncrementRule
from apps.sar import template2026 as T


class Command(BaseCommand):
    help = "Seed the SAR-2026 proforma template (science faculties)."

    def handle(self, *args, **opts):
        tpl, _ = FormTemplate.objects.update_or_create(
            doc_type=T.DOC_TYPE, version=1,
            defaults={"name": T.TPL_NAME, "is_active": True},
        )
        # update-in-place by key — SARValues PROTECT-reference parameters, so
        # sections/params are upserted, never wholesale deleted
        for sec in T.SECTIONS:
            extra_rule = dict(sec.get("rule") or {})
            s, _ = FormSection.objects.update_or_create(
                template=tpl, key=sec["key"],
                defaults={
                    "title": sec["title"], "order": sec["order"],
                    "max_marks": sec["max_marks"], "rule": extra_rule,
                    "help_text": T.SECTION_HELP.get(sec["key"], ""),
                },
            )
            seen = set()
            for p in sec["parameters"]:
                seen.add(p["key"])
                rule = dict(p.get("rule") or {})
                for extra in ("group", "note", "is_input_only"):
                    if extra in p:
                        rule[extra] = p[extra]
                if p["key"] in T.PARAM_GROUPS:
                    rule["group"] = T.PARAM_GROUPS[p["key"]]
                if p["key"] in T.PARAM_NOTES:
                    rule["note"] = T.PARAM_NOTES[p["key"]]
                FormParameter.objects.update_or_create(
                    section=s, key=p["key"],
                    defaults={
                        "label": p["label"], "field_type": p["field_type"],
                        "order": p["order"],
                        "data_source": p.get("data_source", "MANUAL"),
                        "source_spec": p.get("source_spec", {}),
                        "weight": p.get("weight"), "cap": p.get("cap"),
                        "rule": rule,
                        "requires_evidence": p.get("requires_evidence", False),
                        "verifier_role": p.get("verifier_role", ""),
                    },
                )
            # drop params removed from the proforma — only if unreferenced
            for stale in s.parameters.exclude(key__in=seen):
                try:
                    stale.delete()
                except Exception:
                    pass

        GradeBand.objects.filter(template=tpl).delete()
        for b in T.GRADE_BANDS:
            GradeBand.objects.create(
                template=tpl, applies_to_designations=b["designations"],
                label=b["label"], min_pct=b["min"], max_pct=b["max"],
            )

        IncrementRule.objects.filter(template=tpl).delete()
        for r in T.INCREMENT_RULES:
            IncrementRule.objects.create(
                template=tpl,
                appointment_type=r["type"], designation=r["desig"],
                year_min=r.get("year_min"), year_max=r.get("year_max"),
                increment_threshold=r["increment"],
                appreciation_threshold=r["appreciation"],
                extra_increment_threshold=r["extra"],
            )

        n = tpl.sections.count()
        self.stdout.write(self.style.SUCCESS(
            f"SAR-2026 template: {n} sections, "
            f"{FormParameter.objects.filter(section__template=tpl).count()} parameters, "
            f"{tpl.grade_bands.count()} grade bands, {tpl.increment_rules.count()} increment rules"
        ))
