from django.test import TestCase

from apps.core.models import Tenant
from apps.core.tenancy import tenant_context
from apps.org.models import Faculty, OrgUnit, OrgUnitKind, Post, PostKind
from apps.org.uaf_hierarchy import seed_uaf_hierarchy


class UafHierarchySeedTests(TestCase):
    def setUp(self):
        self.tenant = Tenant.objects.create(
            code="uaf-test", name="UAF Test University", status="ACTIVE", is_active=True)

    def seed(self):
        with tenant_context(self.tenant):
            return seed_uaf_hierarchy()

    def test_seeds_complete_official_faculty_hierarchy_idempotently(self):
        self.seed()
        with tenant_context(self.tenant):
            self.assertEqual(Faculty.objects.count(), 9)
            self.assertEqual(OrgUnit.objects.filter(faculty__isnull=False).count() > 40, True)
            self.assertEqual(Post.objects.filter(kind=PostKind.DEAN).count(), 9)
            self.assertEqual(OrgUnit.objects.filter(kind=OrgUnitKind.DEPARTMENT).count(), 65)
            self.assertEqual(OrgUnit.objects.filter(kind=OrgUnitKind.INSTITUTE).count(), 12)
            self.assertTrue(OrgUnit.objects.filter(code="NIFSAT", kind=OrgUnitKind.INSTITUTE).exists())
            self.assertTrue(OrgUnit.objects.filter(code="PHARMACY", kind=OrgUnitKind.DEPARTMENT).exists())
            self.assertTrue(OrgUnit.objects.filter(code="ORIC", kind=OrgUnitKind.OFFICE).exists())
            self.assertTrue(OrgUnit.objects.filter(code="REGISTRAR-OFFICE", kind=OrgUnitKind.OFFICE).exists())
            self.assertTrue(OrgUnit.objects.filter(code="TREASURER-OFFICE", kind=OrgUnitKind.OFFICE).exists())
            self.assertTrue(OrgUnit.objects.filter(code="CONTROLLER-EXAM", kind=OrgUnitKind.OFFICE).exists())
            self.assertTrue(Post.objects.filter(kind=PostKind.ORIC_HEAD, org_unit__code="ORIC").exists())
            self.assertEqual(OrgUnit.objects.filter(parent__code="ORIC").count(), 3)
            self.assertTrue(OrgUnit.objects.filter(code="ORIC-COMMERCIALIZATION", parent__code="ORIC").exists())
            self.assertTrue(OrgUnit.objects.filter(code="TTS-COLLEGE", is_constituent=True).exists())
            cs = OrgUnit.objects.get(code="CS")
            self.assertEqual(cs.faculty.code, "SCI")
            self.assertEqual(cs.name, "Department of Computer Science")
            counts = (Faculty.objects.count(), OrgUnit.objects.count(), Post.objects.count())
        self.seed()
        with tenant_context(self.tenant):
            self.assertEqual(
                counts,
                (Faculty.objects.count(), OrgUnit.objects.count(), Post.objects.count()),
            )

    def test_legacy_computing_faculty_is_rebased_without_losing_workflow_identity(self):
        with tenant_context(self.tenant):
            from apps.org.models import Campus
            campus = Campus.objects.create(name="Main Campus", code="MAIN", is_main=True)
            legacy = Faculty.objects.create(name="Faculty of Computing", code="FC", campus=campus)
            legacy_id = legacy.id
        self.seed()
        with tenant_context(self.tenant):
            self.assertFalse(Faculty.objects.filter(code="FC").exists())
            sciences = Faculty.objects.get(code="SCI")
            self.assertEqual(sciences.id, legacy_id)
            self.assertEqual(sciences.name, "Faculty of Sciences")
            dean_post = Post.objects.get(kind=PostKind.DEAN, org_unit__faculty=sciences)
            self.assertEqual(dean_post.org_unit.code, "DEAN-SCI")
