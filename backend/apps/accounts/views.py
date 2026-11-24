from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import models
from django.core.mail import send_mail
from django.utils import timezone
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.audit.services import log
from apps.people.models import Employee

from .models import AccountClaimRequest, AttendanceRecord, ClaimStatus, OTPChallenge
from .serializers import (
    AttendanceSerializer,
    ClaimStartSerializer,
    ClaimVerifySerializer,
    UserSerializer,
)

User = get_user_model()
OTP_RESEND_COOLDOWN = 60  # seconds


class MeView(APIView):
    def get(self, request):
        return Response(UserSerializer(request.user).data)


class AttendanceTodayView(APIView):
    """Today's presence record for the logged-in employee (+ server time)."""

    def get(self, request):
        rec = AttendanceRecord.objects.filter(
            user=request.user, date=timezone.localdate()
        ).first()
        return Response({
            "record": AttendanceSerializer(rec).data if rec else None,
            "server_now": timezone.now().isoformat(),
        })


class AttendancePresentView(APIView):
    """Mark present — first call of the day sets check_in (idempotent)."""

    def post(self, request):
        rec, created = AttendanceRecord.objects.get_or_create(
            user=request.user, date=timezone.localdate(),
            defaults={"check_in": timezone.now()},
        )
        log(request.user, "ATTENDANCE_PRESENT", "AttendanceRecord", str(rec.id),
            after={"date": str(rec.date), "created": created})
        return Response(
            AttendanceSerializer(rec).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class AttendanceListView(APIView):
    def get(self, request):
        recs = AttendanceRecord.objects.filter(user=request.user)[:30]
        return Response(AttendanceSerializer(recs, many=True).data)


class ThrottledTokenObtainPairView(TokenObtainPairView):
    throttle_scope = "auth"


class ThrottledTokenRefreshView(TokenRefreshView):
    throttle_scope = "auth"


class ClaimStartView(APIView):
    """Step 1: match master employee record, send OTP."""
    permission_classes = [permissions.AllowAny]
    throttle_scope = "claim"

    def post(self, request):
        s = ClaimStartSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data

        employee = Employee.objects.filter(p_no=d["p_no"], is_active=True).first()

        # resend cooldown — refuse OTP spam against the same record
        recent = OTPChallenge.objects.filter(
            claim__p_no=d["p_no"],
            created_at__gte=timezone.now() - timezone.timedelta(seconds=OTP_RESEND_COOLDOWN),
        ).exists()
        if recent:
            return Response(
                {"detail": "A code was sent recently. Wait a minute before retrying."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        claim = AccountClaimRequest.objects.create(
            p_no=d["p_no"], cnic=d["cnic"], email=d["email"],
            ip_address=request.META.get("REMOTE_ADDR"),
        )

        # blank master CNIC → identity can't be verified online; reject rather
        # than accepting any CNIC (same message as a miss — no oracle leak)
        if not employee or not employee.cnic or employee.cnic != d["cnic"]:
            claim.status = ClaimStatus.REJECTED
            claim.rejection_reason = "No matching employee record."
            claim.save(update_fields=["status", "rejection_reason"])
            log(None, "CLAIM_REJECTED", "CLAIM", str(claim.id),
                after={"p_no": d["p_no"], "reason": "no match"},
                ip=request.META.get("REMOTE_ADDR"))
            return Response(
                {"detail": "No employee record matches the provided P.No/CNIC."},
                status=status.HTTP_404_NOT_FOUND,
            )
        if employee.user_id:
            claim.status = ClaimStatus.REJECTED
            claim.rejection_reason = "Account already claimed."
            claim.save(update_fields=["status", "rejection_reason"])
            return Response({"detail": "This employee record is already claimed."}, status=409)

        otp = OTPChallenge.issue(claim, ttl_minutes=settings.CLAIM_OTP_TTL_MINUTES)
        target = employee.official_email or d["email"]
        send_mail(
            "UNI-MASS account verification code",
            f"Your verification code is {otp.code} "
            f"(valid {settings.CLAIM_OTP_TTL_MINUTES} minutes).",
            None, [target], fail_silently=True,
        )
        claim.status = ClaimStatus.OTP_SENT
        claim.save(update_fields=["status"])
        return Response({"claim_id": str(claim.id), "sent_to": target[:3] + "***"})


class ClaimVerifyView(APIView):
    """Step 2: verify OTP, create account linked to employee."""
    permission_classes = [permissions.AllowAny]
    throttle_scope = "claim"

    def post(self, request):
        s = ClaimVerifySerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data

        claim = AccountClaimRequest.objects.filter(id=d["claim_id"]).first()
        if not claim or claim.status != ClaimStatus.OTP_SENT:
            return Response({"detail": "Invalid claim."}, status=400)
        if claim.attempts >= settings.CLAIM_MAX_ATTEMPTS:
            claim.status = ClaimStatus.REJECTED
            claim.rejection_reason = "Too many failed attempts."
            claim.save(update_fields=["status", "rejection_reason"])
            return Response(
                {"detail": "Too many failed attempts. Start a new claim."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        otp = claim.otps.filter(consumed=False).order_by("-created_at").first()
        if not otp or not otp.valid or otp.code != d["code"]:
            claim.attempts += 1
            claim.save(update_fields=["attempts"])
            return Response({"detail": "Invalid or expired code."}, status=400)

        employee = Employee.objects.get(p_no=claim.p_no)
        email = employee.official_email or claim.email
        if User.objects.filter(
            models.Q(email=email) | models.Q(username=claim.p_no)
        ).exists():
            return Response(
                {"detail": "An account for this record already exists."},
                status=status.HTTP_409_CONFLICT)

        otp.consumed = True
        otp.save(update_fields=["consumed"])
        user = User.objects.create_user(
            username=claim.p_no, email=employee.official_email or claim.email,
            password=d["password"], first_name=employee.full_name,
        )
        employee.user = user
        employee.save(update_fields=["user"])
        claim.status = ClaimStatus.COMPLETED
        claim.save(update_fields=["status"])
        return Response({"detail": "Account created. You can sign in now."}, status=201)
