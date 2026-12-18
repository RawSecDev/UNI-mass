"""People API tests — write lockdown, masking, self-edit, change requests."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import UserRole
from apps.people.models import Employee

User = get_user_model()


def _user(email, staff=False):
    user = User.objects.create_user(email.split("@")[0], email, "x12345678")
    if staff:
        UserRole.objects.create(user=user, role="ADMIN")
    return user


def _employee(user, p_no):
    return Employee.objects.create(
        user=user, p_no=p_no, full_name=f"Test {p_no}", designation="LECTURER",
        appointment_type="BPS_REGULAR", official_email=f"{p_no}@t.edu",
        cnic="11111-1111111-1", bank_account="PK1", is_active=True)


class PeopleApiTest(TestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()  # isolate throttle state
        self.c = APIClient()
        self.owner = _user("a@t.edu")
        self.other = _user("b@t.edu")
        self.staff = _user("hr@t.edu", staff=True)
        self.emp = _employee(self.owner, "T-A")
        _employee(self.other, "T-B")

    def _auth(self, user):
        r = self.c.post("/api/v1/auth/token/",
                        {"email": user.email, "password": "x12345678"}, format="json")
        self.c.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")

    def test_nonstaff_list_sees_only_self(self):
        self._auth(self.other)
        r = self.c.get("/api/v1/people/employees/")
        p_nos = [e["p_no"] for e in r.data["results"]]
        self.assertEqual(p_nos, ["T-B"])

    def test_sensitive_fields_masked_for_nonstaff(self):
        self._auth(self.other)
        r = self.c.get("/api/v1/people/employees/")
        self.assertNotIn("cnic", r.data["results"][0])
        self.assertNotIn("bank_account", r.data["results"][0])

    def test_nonstaff_cannot_patch_others_record(self):
        self._auth(self.other)
        r = self.c.patch(f"/api/v1/people/employees/{self.emp.pk}/",
                         {"bank_account": "HACKED"}, format="json")
        self.assertEqual(r.status_code, 403)
        self.emp.refresh_from_db()
        self.assertEqual(self.emp.bank_account, "PK1")

    def test_owner_self_edit_allowed_fields(self):
        self._auth(self.owner)
        r = self.c.patch("/api/v1/people/employees/me/",
                         {"cell": "0300999"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.emp.refresh_from_db()
        self.assertEqual(self.emp.cell, "0300999")

    def test_me_returns_completeness(self):
        self._auth(self.owner)
        r = self.c.get("/api/v1/people/employees/me/")
        self.assertIn("completeness", r.data)
        self.assertIn("missing", r.data["completeness"])

    def test_change_request_flow(self):
        self._auth(self.owner)
        r = self.c.post("/api/v1/people/employees/me/request_change/",
                        {"field": "full_name", "new_value": "New Name",
                         "reason": "typo"}, format="json")
        self.assertEqual(r.status_code, 201)
        cr_id = r.data["id"]
        # non-staff cannot decide
        self._auth(self.other)
        r = self.c.post(f"/api/v1/people/change-requests/{cr_id}/decide/",
                        {"approve": True}, format="json")
        self.assertEqual(r.status_code, 403)
        # staff sees it in the pending queue, approves → value applied, queue empties
        self._auth(self.staff)
        r = self.c.get("/api/v1/people/change-requests/?pending=1")
        self.assertEqual([row["id"] for row in r.data["results"]], [cr_id])
        r = self.c.post(f"/api/v1/people/change-requests/{cr_id}/decide/",
                        {"approve": True}, format="json")
        self.assertEqual(r.status_code, 200)
        self.emp.refresh_from_db()
        self.assertEqual(self.emp.full_name, "New Name")
        r = self.c.get("/api/v1/people/change-requests/?pending=1")
        self.assertEqual(r.data["results"], [])


    def test_staff_detail_includes_profile_rows_and_can_patch_master_bio(self):
        from apps.people.models import Qualification
        Qualification.objects.create(employee=self.emp, degree="PhD", institute="UAF")
        self._auth(self.staff)
        r = self.c.get(f"/api/v1/people/employees/{self.emp.pk}/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["qualifications"][0]["degree"], "PhD")
        r = self.c.patch(f"/api/v1/people/employees/{self.emp.pk}/", {
            "date_of_birth": "1990-01-15",
            "date_of_joining": "2020-02-01",
            "cnic": "12345-1234567-1",
            "cell": "03001234567",
        }, format="json")
        self.assertEqual(r.status_code, 200)
        self.emp.refresh_from_db()
        self.assertEqual(str(self.emp.date_of_birth), "1990-01-15")
        self.assertEqual(self.emp.cell, "03001234567")


    def test_staff_detail_includes_profile_rows_and_can_patch_master_bio_sqlite_shape(self):
        from apps.people.models import Qualification
        q = Qualification.objects.create(employee=self.emp, degree="PhD", institute="UAF")
        self._auth(self.staff)
        r = self.c.get(f"/api/v1/people/employees/{self.emp.pk}/")
        self.assertEqual(r.status_code, 200)
        # Regression contract: nested verification rows must be primitive JSON-safe
        # values, not model/UUID/date objects that make DRF response rendering hang.
        row = r.data["qualifications"][0]
        self.assertEqual(row["degree"], "PhD")
        self.assertIsInstance(row["id"], str)
        self.assertEqual(row["id"], str(q.pk))
        self.assertIsInstance(row["tenant"], str)

    def test_change_request_date_value_is_coerced_when_approved(self):
        self._auth(self.owner)
        r = self.c.post("/api/v1/people/employees/me/request_change/", {
            "field": "date_of_birth", "new_value": "1991-05-20", "reason": "HR correction",
        }, format="json")
        self.assertEqual(r.status_code, 201)
        self._auth(self.staff)
        r = self.c.post(f"/api/v1/people/change-requests/{r.data['id']}/decide/", {"approve": True}, format="json")
        self.assertEqual(r.status_code, 200)
        self.emp.refresh_from_db()
        self.assertEqual(str(self.emp.date_of_birth), "1991-05-20")

    def test_self_editable_field_rejected_as_change_request(self):
        self._auth(self.owner)
        r = self.c.post("/api/v1/people/employees/me/request_change/",
                        {"field": "cell", "new_value": "0"}, format="json")
        self.assertEqual(r.status_code, 400)


class DirectoryScopeTest(TestCase):
    """Jurisdiction-scoped employee directory for post holders."""

    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        from apps.org.models import AuthorityAssignment, Campus, Faculty, OrgUnit, Post
        self.c = APIClient()
        campus = Campus.objects.create(name="Main", code="MAIN")
        self.fac = Faculty.objects.create(name="F1", code="F1", campus=campus)
        self.d1 = OrgUnit.objects.create(name="D1", code="D1", faculty=self.fac)
        self.d2 = OrgUnit.objects.create(name="D2", code="D2", faculty=self.fac)
        # HoD holds a post in D1; plain user holds nothing
        self.hod = _user("hod@t.edu")
        post = Post.objects.create(title="Chairman", kind="HOD", org_unit=self.d1)
        AuthorityAssignment.objects.create(
            user=self.hod, post=post, start_date="2026-01-01")
        self.dean = _user("dean@t.edu")
        post_d = Post.objects.create(title="Dean", kind="DEAN", org_unit=self.d1)
        AuthorityAssignment.objects.create(
            user=self.dean, post=post_d, start_date="2026-01-01")
        self.plain = _user("plain@t.edu")
        # employees in both depts
        for pn, dept in (("T-D1", self.d1), ("T-D2", self.d2)):
            Employee.objects.create(
                p_no=pn, full_name=f"E {pn}", designation="LECTURER",
                appointment_type="BPS_REGULAR", official_email=f"{pn}@t.edu",
                org_unit=dept, faculty=self.fac, cnic="1", bank_account="x",
                is_active=True)

    def _auth(self, user):
        r = self.c.post("/api/v1/auth/token/",
                        {"email": user.email, "password": "x12345678"}, format="json")
        self.c.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")

    def test_hod_sees_own_dept_only(self):
        self._auth(self.hod)
        p_nos = [e["p_no"] for e in self.c.get("/api/v1/people/employees/").data["results"]]
        self.assertEqual(p_nos, ["T-D1"])
        # search across jurisdiction returns nothing outside it
        r = self.c.get("/api/v1/people/employees/?search=D2")
        self.assertEqual(len(r.data["results"]), 0)

    def test_dean_sees_whole_faculty(self):
        self._auth(self.dean)
        p_nos = [e["p_no"] for e in self.c.get("/api/v1/people/employees/").data["results"]]
        self.assertEqual(sorted(p_nos), ["T-D1", "T-D2"])

    def test_plain_user_still_self_only(self):
        self._auth(self.plain)
        self.assertEqual(len(self.c.get("/api/v1/people/employees/").data["results"]), 0)

    def test_vc_role_sees_all(self):
        from apps.accounts.models import UserRole
        vc = _user("vc@t.edu")
        UserRole.objects.create(user=vc, role="VC")
        self._auth(vc)
        self.assertEqual(len(self.c.get("/api/v1/people/employees/").data["results"]), 2)
