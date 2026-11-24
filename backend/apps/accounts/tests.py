"""Claim flow tests — OTP issue, lockout, resend cooldown, happy path."""
from django.conf import settings
from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import AccountClaimRequest, ClaimStatus, OTPChallenge
from apps.people.models import Employee


class ClaimFlowTest(TestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()  # isolate throttle state
        self.c = APIClient()
        self.emp = Employee.objects.create(
            p_no="T-CLM", full_name="Claimable", cnic="3520212345671",
            official_email="clm@t.edu", designation="LECTURER",
            appointment_type="BPS_REGULAR", is_active=True)

    def _start(self):
        return self.c.post("/api/v1/accounts/claim/start/",
                           {"p_no": "T-CLM", "cnic": self.emp.cnic,
                            "email": "x@t.edu"}, format="json")

    def test_no_matching_record_404(self):
        r = self.c.post("/api/v1/accounts/claim/start/",
                        {"p_no": "NOPE", "cnic": "1", "email": "x@t.edu"},
                        format="json")
        self.assertEqual(r.status_code, 404)

    def test_happy_path_creates_user(self):
        r = self._start()
        self.assertEqual(r.status_code, 200)
        claim = AccountClaimRequest.objects.get(p_no="T-CLM")
        otp = claim.otps.latest("created_at")
        r = self.c.post("/api/v1/accounts/claim/verify/",
                        {"claim_id": str(claim.id), "code": otp.code,
                         "password": "pw12345678"}, format="json")
        self.assertEqual(r.status_code, 201)
        self.emp.refresh_from_db()
        self.assertEqual(self.emp.user.email, "clm@t.edu")

    def test_lockout_after_max_attempts(self):
        self._start()
        claim = AccountClaimRequest.objects.get(p_no="T-CLM")
        for _ in range(settings.CLAIM_MAX_ATTEMPTS):
            self.c.post("/api/v1/accounts/claim/verify/",
                        {"claim_id": str(claim.id), "code": "000000",
                         "password": "x12345678"}, format="json")
        otp = claim.otps.latest("created_at")
        r = self.c.post("/api/v1/accounts/claim/verify/",
                        {"claim_id": str(claim.id), "code": otp.code,
                         "password": "pw12345678"}, format="json")
        self.assertEqual(r.status_code, 429)

    def test_resend_cooldown(self):
        self._start()
        r = self._start()
        self.assertEqual(r.status_code, 429)

    def test_blank_master_cnic_cannot_claim(self):
        self.emp.cnic = ""
        self.emp.save(update_fields=["cnic"])
        r = self.c.post("/api/v1/accounts/claim/start/",
                        {"p_no": "T-CLM", "cnic": "9999999999999",
                         "email": "x@t.edu"}, format="json")
        self.assertEqual(r.status_code, 404)


class AttendanceTest(TestCase):
    def setUp(self):
        from django.contrib.auth import get_user_model
        self.user = get_user_model().objects.create_user(
            username="att1", email="att@t.edu", password="pw12345678")
        self.c = APIClient()
        self.c.force_authenticate(self.user)

    def test_mark_present_idempotent(self):
        r1 = self.c.post("/api/v1/accounts/attendance/present/")
        self.assertEqual(r1.status_code, 201)
        r2 = self.c.post("/api/v1/accounts/attendance/present/")
        self.assertEqual(r2.status_code, 200)
        self.assertEqual(r1.data["id"], r2.data["id"])

    def test_today_and_duty_end(self):
        self.c.post("/api/v1/accounts/attendance/present/")
        r = self.c.get("/api/v1/accounts/attendance/today/")
        self.assertIsNotNone(r.data["record"])
        from datetime import datetime
        ci = datetime.fromisoformat(r.data["record"]["check_in"])
        de = datetime.fromisoformat(r.data["record"]["duty_end"])
        self.assertEqual((de - ci).total_seconds(), 8 * 3600)
        lst = self.c.get("/api/v1/accounts/attendance/")
        self.assertEqual(len(lst.data), 1)
