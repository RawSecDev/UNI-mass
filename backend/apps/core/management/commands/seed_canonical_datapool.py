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
            self.stdout.write(f"{tenant.code}: canonical datapool seeded")

    def _periods(self):
        rows = [
            ("ay-2025-26", "Academic Year 2025-26", "ACADEMIC_YEAR", date(2025, 9, 1), date(2026, 8, 31), True),
            ("fy-2025-26", "Fiscal Year 2025-26", "FISCAL_YEAR", date(2025, 7, 1), date(2026, 6, 30), True),
            ("cy-2026", "Calendar Year 2026", "CALENDAR_YEAR", date(2026, 1, 1), date(2026, 12, 31), True),
            ("fall-2025", "Fall 2025", "SEMESTER", date(2025, 9, 1), date(2026, 1, 31), False),
            ("spring-2026", "Spring 2026", "SEMESTER", date(2026, 2, 1), date(2026, 6, 30), True),
        ]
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
