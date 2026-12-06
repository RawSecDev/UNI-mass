"""Seed canonical reporting periods and controlled vocabularies for tenants."""
from datetime import date

from django.core.management.base import BaseCommand

from apps.core.models import ReportingPeriod, Tenant, Term, TermMapping, Vocabulary
from apps.core.tenancy import tenant_context


class Command(BaseCommand):
    help = "Idempotently seed canonical periods and controlled vocabulary terms."

    def handle(self, *args, **opts):
        for tenant in Tenant.objects.all():
            with tenant_context(tenant):
                self._periods()
                self._vocabularies()
                self._semantic_layer()
                self._quality_rules()
            self.stdout.write(f"{tenant.code}: canonical datapool seeded")

    def _periods(self):
        rows = [
            ("ay-2025-26", "Academic Year 2025-26", "ACADEMIC_YEAR", date(2025, 9, 1), date(2026, 8, 31), True),
            ("fy-2025-26", "Fiscal Year 2025-26", "FISCAL_YEAR", date(2025, 7, 1), date(2026, 6, 30), True),
            ("fall-2025", "Fall 2025", "SEMESTER", date(2025, 9, 1), date(2026, 1, 31), False),
            ("spring-2026", "Spring 2026", "SEMESTER", date(2026, 2, 1), date(2026, 6, 30), True),
        ]
        for year in range(2023, 2027):
            rows.append((f"cy-{year}", f"Calendar Year {year}", "CALENDAR_YEAR", date(year, 1, 1), date(year, 12, 31), year == 2026))
        for code, label, kind, start, end, current in rows:
            ReportingPeriod.objects.update_or_create(
                kind=kind, code=code,
                defaults={"label": label, "start_date": start, "end_date": end, "is_current": current})

    def _vocabularies(self):
        degree_vocab, _ = Vocabulary.objects.get_or_create(code="degree_type", defaults={"label": "Degree type"})
        degree_rows = ["BS", "MS", "MPHIL", "PHD", "POSTDOC"]
        terms = {}
        for i, code in enumerate(degree_rows):
            terms[code], _ = Term.objects.get_or_create(
                vocabulary=degree_vocab, code=code,
                defaults={"label": code.title(), "sort_order": i})
            TermMapping.objects.get_or_create(
                term=terms[code], target_system="HEC_HES",
                defaults={"target_code": code, "target_label": code.title()})
        pub_vocab, _ = Vocabulary.objects.get_or_create(code="publication_type", defaults={"label": "Publication type"})
        for i, (code, label) in enumerate([
            ("JOURNAL_IF", "Impact-factor journal"), ("JOURNAL_NON_IF", "Non-impact-factor journal"),
            ("CONFERENCE", "Conference"), ("BOOK", "Book"), ("BOOK_CHAPTER", "Book chapter"),
            ("POPULAR", "Popular article"), ("ABSTRACT", "Abstract")]):
            term, _ = Term.objects.get_or_create(vocabulary=pub_vocab, code=code,
                defaults={"label": label, "sort_order": i})
            TermMapping.objects.get_or_create(term=term, target_system="SAR2026",
                defaults={"target_code": code, "target_label": label})

    def _semantic_layer(self):
        from apps.datapool.models import Dataset, Metric, ReportColumn, ReportSection, ReportTemplate
        pubs, _ = Dataset.objects.update_or_create(
            code="verified_publications",
            defaults={"label": "Verified publication register", "base_model": "oric.Publication", "trust": "VERIFIED_ONLY"})
        canonical_pubs, _ = Dataset.objects.update_or_create(
            code="canonical_verified_publications",
            defaults={"label": "Distinct verified publications", "base_model": "oric.CanonicalWork",
                      "default_filters": {"kind": "PUBLICATION", "claims__publication__status": "VERIFIED"}, "trust": "ALL"})
        Metric.objects.update_or_create(
            code="verified_publication_count",
            defaults={"label": "Distinct verified publication count", "dataset": canonical_pubs, "aggregation": "DISTINCT", "field": "pk", "unit": "publications"})
        grants, _ = Dataset.objects.update_or_create(
            code="verified_grants",
            defaults={"label": "Verified grant register", "base_model": "oric.ResearchGrant", "trust": "VERIFIED_ONLY"})
        canonical_grants, _ = Dataset.objects.update_or_create(
            code="canonical_verified_grants",
            defaults={"label": "Distinct verified grants", "base_model": "oric.CanonicalWork",
                      "default_filters": {"kind": "GRANT", "claims__grant__status": "VERIFIED"}, "trust": "ALL"})
        Metric.objects.update_or_create(
            code="verified_grant_count",
            defaults={"label": "Distinct verified grant count", "dataset": canonical_grants, "aggregation": "DISTINCT", "field": "pk", "unit": "grants"})
        tpl, _ = ReportTemplate.objects.get_or_create(
            code="ORIC_RESEARCH_SUMMARY", version=1,
            defaults={"label": "ORIC research summary", "regulator": "ORIC", "output_kinds": ["json", "xlsx"]})
        sec, _ = ReportSection.objects.get_or_create(
            template=tpl, key="summary", defaults={"heading": "Research summary", "dataset": pubs, "order": 1})
        ReportColumn.objects.get_or_create(
            section=sec, key="publications", defaults={"header": "Verified publications", "source_kind": "metric", "source": "verified_publication_count", "order": 1})
        ReportColumn.objects.get_or_create(
            section=sec, key="grants", defaults={"header": "Verified grants", "source_kind": "metric", "source": "verified_grant_count", "order": 2})

        # ORIC/departmental KPI template: every count is a configured metric over
        # the verified datapool, so adding a regulator section is data rather than
        # a new hand-coded exporter.
        kpi_specs = [
            ("verified_projects", "Verified projects", "oric.Project", "verified_project_count", "projects"),
            ("verified_patents", "Verified patents", "oric.Patent", "verified_patent_count", "patents"),
            ("verified_startups", "Verified startups", "oric.Startup", "verified_startup_count", "startups"),
            ("verified_awards", "Verified awards", "oric.Award", "verified_award_count", "awards"),
            ("verified_supervisions", "Verified supervisions", "oric.Supervision", "verified_supervision_count", "supervisions"),
            ("verified_consultancies", "Verified consultancies", "oric.ConsultancyAgreement", "verified_consultancy_count", "consultancies"),
        ]
        Dataset.objects.update_or_create(
            code="teaching_assignments",
            defaults={"label": "Teaching assignments / timetable", "base_model": "oric.TeachingAssignment", "trust": "ALL"})
        Dataset.objects.update_or_create(
            code="program_enrollments",
            defaults={"label": "Program enrollment aggregates", "base_model": "org.ProgramEnrollment", "trust": "ALL"})
        metric_codes = ["verified_publication_count", "verified_grant_count"]
        for ds_code, ds_label, base_model, metric_code, unit in kpi_specs:
            ds, _ = Dataset.objects.update_or_create(
                code=ds_code, defaults={"label": ds_label, "base_model": base_model, "trust": "VERIFIED_ONLY"})
            Metric.objects.update_or_create(
                code=metric_code, defaults={"label": ds_label, "dataset": ds, "aggregation": "COUNT", "unit": unit})
            metric_codes.append(metric_code)
        kpi, _ = ReportTemplate.objects.update_or_create(
            code="ORIC_KPI", version=1,
            defaults={"label": "ORIC annual KPI summary", "regulator": "HEC_ORIC", "output_kinds": ["json", "xlsx"]})
        ksec, _ = ReportSection.objects.update_or_create(
            template=kpi, key="summary", defaults={"heading": "Annual ORIC KPI summary", "order": 1})
        for order, code in enumerate(metric_codes, 1):
            ReportColumn.objects.update_or_create(
                section=ksec, key=code,
                defaults={"header": code.replace("_", " ").title(), "source_kind": "metric", "source": code, "order": order})

    def _quality_rules(self):
        from apps.datapool.models import Dataset, QualityRule
        pubs = Dataset.objects.get(code="verified_publications")
        grants = Dataset.objects.get(code="verified_grants")
        rows = [
            ("publication_title_required", pubs, "BLOCKER", {"type": "required", "field": "title"}, "Publication title is required."),
            ("publication_evidence_required", pubs, "BLOCKER", {"type": "evidence_required", "statuses": ["VERIFIED"]}, "Verified publication requires row-level evidence."),
            ("publication_year_range", pubs, "WARN", {"type": "range", "field": "year", "min": 1950, "max": 2100}, "Publication year is outside the valid range."),
            ("grant_amount_nonnegative", grants, "WARN", {"type": "range", "field": "amount_million", "min": 0}, "Grant amount must not be negative."),
            ("grant_evidence_required", grants, "BLOCKER", {"type": "evidence_required", "statuses": ["VERIFIED"]}, "Verified grant requires row-level evidence."),
        ]
        for code, dataset, severity, check, message in rows:
            QualityRule.objects.update_or_create(
                code=code,
                defaults={"label": message, "dataset": dataset, "severity": severity,
                          "check_spec": check, "message": message, "templates": ["ORIC_RESEARCH_SUMMARY"]})
