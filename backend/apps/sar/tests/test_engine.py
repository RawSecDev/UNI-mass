"""Scoring-engine fixture tests — fabricated people only."""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from django.core.management import call_command
from apps.forms.models import FormParameter, FormTemplate
from apps.org.models import Campus, Faculty, OrgUnit
from apps.people.models import AppointmentType, Designation, Employee
from apps.sar.engine import resolve_outcome, score_sar
from apps.sar.models import EvaluationCycle, SAR, SARValue

User = get_user_model()


def make_employee(desig=Designation.ASST_PROF, appt=AppointmentType.BPS_REGULAR, unit=None):
    u = User.objects.create_user(f"u{User.objects.count()}", f"u{User.objects.count()}@d.edu", "x")
    return Employee.objects.create(
        user=u, p_no=f"T-{User.objects.count():04d}", full_name="Test Person",
        designation=desig, appointment_type=appt, org_unit=unit, bps_grade=19,
    )


class EngineTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_sar2026")
        cls.tpl = FormTemplate.objects.get(doc_type="SAR", version=1)
        cls.cycle = EvaluationCycle.objects.create(
            name="SAR 2026", template=cls.tpl,
            period_from="2026-01-01", period_to="2026-12-31", status="OPEN",
        )
        campus = Campus.objects.create(name="C", code="C")
        fac = Faculty.objects.create(name="F", code="F", campus=campus)
        cls.dept = OrgUnit.objects.create(name="CS", code="CS", kind="DEPARTMENT", faculty=fac)
        cls.mathstat = OrgUnit.objects.create(name="MathStat", code="MATHSTAT", kind="DEPARTMENT", faculty=fac)

    def sar(self, emp):
        return SAR.objects.create(cycle=self.cycle, employee=emp)

    def param(self, key):
        return FormParameter.objects.get(section__template=self.tpl, key=key)

    def put(self, sar, key, number=None, amount=None):
        SARValue.objects.create(
            sar=sar, parameter=self.param(key), number=number, amount_million=amount
        )

    def test_weight_times_count_with_cap(self):
        sar = self.sar(make_employee(unit=self.dept))
        self.put(sar, "a2_phd_prod_sup", number=10)   # 10 × 4 = 40, section-capped
        b = score_sar(sar)
        self.assertEqual(b["params"]["a2_phd_prod_sup"]["claimed"], 40.0)
        self.assertEqual(b["sections"]["A"]["claimed"], 40.0)  # A max = 40
        self.assertEqual(b["grand"], 40.0)

    def test_ratio_formula(self):
        sar = self.sar(make_employee(unit=self.dept))
        self.put(sar, "a1_approved_hours", number=24)
        self.put(sar, "a1_teaching", number=18)      # 18/24 × 18 = 13.5
        b = score_sar(sar)
        self.assertAlmostEqual(b["params"]["a1_teaching"]["claimed"], 13.5)

    def test_ratio_capped_at_max(self):
        sar = self.sar(make_employee(unit=self.dept))
        self.put(sar, "a1_approved_hours", number=18)
        self.put(sar, "a1_teaching", number=30)      # ratio >1 → cap 18
        b = score_sar(sar)
        self.assertEqual(b["params"]["a1_teaching"]["claimed"], 18.0)

    def test_parameter_cap(self):
        sar = self.sar(make_employee(unit=self.dept))
        self.put(sar, "b2_copi_funding", amount=Decimal("30"))  # 30×0.25=7.5 → cap 5
        b = score_sar(sar)
        self.assertEqual(b["params"]["b2_copi_funding"]["claimed"], 5.0)

    def test_mathstat_variant(self):
        sar = self.sar(make_employee(unit=self.mathstat))
        self.put(sar, "e1_farm", number=5)  # 5×4=20 → E capped at 10 for Math&Stat
        b = score_sar(sar)
        self.assertEqual(b["sections"]["E"]["claimed"], 10.0)
        self.assertEqual(b["sections"]["E"]["max"], 10.0)

    def test_normal_section_cap(self):
        sar = self.sar(make_employee(unit=self.dept))
        self.put(sar, "e1_farm", number=5)  # → E capped at 5
        b = score_sar(sar)
        self.assertEqual(b["sections"]["E"]["claimed"], 5.0)

    def test_grade_and_increment_bps_asst_prof(self):
        emp = make_employee(unit=self.dept)
        sar = self.sar(emp)
        out = resolve_outcome(sar, Decimal("75"), Decimal("6"))
        self.assertEqual(out["grade_label"], "Good")
        self.assertTrue(out["increment_eligible"])
        self.assertFalse(out["appreciation_letter"])
        # pen picture below "Good" blocks the increment
        out2 = resolve_outcome(sar, Decimal("75"), Decimal("4"))
        self.assertFalse(out2["increment_eligible"])

    def test_tts_thresholds(self):
        emp = make_employee(desig=Designation.PROFESSOR, appt=AppointmentType.TTS, unit=self.dept)
        sar = self.sar(emp)
        out = resolve_outcome(sar, Decimal("85"), Decimal("7"))
        self.assertTrue(out["increment_eligible"])
        self.assertTrue(out["appreciation_letter"])   # TTS ≥85
        self.assertFalse(out["extra_increment"])       # needs ≥95

    def test_double_increment(self):
        emp = make_employee(unit=self.dept)
        sar = self.sar(emp)
        out = resolve_outcome(sar, Decimal("92"), Decimal("8"))
        self.assertTrue(out["extra_increment"])        # BPS ≥90
