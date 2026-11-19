"""People API tests — write lockdown, masking, self-edit, change requests."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.people.models import Employee, ProfileChangeRequest

User = get_user_model()


def _user(email, staff=False):
    return User.objects.create_user(
        email.split("@")[0], email, "x12345678", is_staff=staff)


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
        # staff approves → value applied
        self._auth(self.staff)
        r = self.c.post(f"/api/v1/people/change-requests/{cr_id}/decide/",
                        {"approve": True}, format="json")
        self.assertEqual(r.status_code, 200)
        self.emp.refresh_from_db()
        self.assertEqual(self.emp.full_name, "New Name")

    def test_self_editable_field_rejected_as_change_request(self):
        self._auth(self.owner)
        r = self.c.post("/api/v1/people/employees/me/request_change/",
                        {"field": "cell", "new_value": "0"}, format="json")
        self.assertEqual(r.status_code, 400)
