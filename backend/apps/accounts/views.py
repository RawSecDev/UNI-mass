from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import models
from django.core.mail import send_mail
from django.utils import timezone
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.serializers import TokenBlacklistSerializer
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


def _set_token_cookies(resp, data):
    """Store JWTs in HttpOnly cookies. JavaScript keeps only the access token in
    memory for Bearer writes; the refresh token is never exposed to frontend code."""
    secure = settings.AUTH_COOKIE_SECURE
    access_age = int(settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"].total_seconds())
    refresh_age = int(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds())
    if data.get("access"):
        resp.set_cookie("unimass_access", data["access"], max_age=access_age,
                        httponly=True, secure=secure, samesite="Strict", path="/")
    if data.get("refresh"):
        resp.set_cookie("unimass_refresh", data["refresh"], max_age=refresh_age,
                        httponly=True, secure=secure, samesite="Strict", path="/")


class ThrottledTokenObtainPairView(TokenObtainPairView):
    throttle_scope = "auth"

    def post(self, request, *args, **kwargs):
        resp = super().post(request, *args, **kwargs)
        if resp.status_code == 200:
            _set_token_cookies(resp, resp.data)
            resp.data = {k: v for k, v in resp.data.items() if k != "refresh"}
        return resp


class ThrottledTokenRefreshView(TokenRefreshView):
    throttle_scope = "auth"

    def post(self, request, *args, **kwargs):
        data = request.data.copy() if hasattr(request.data, "copy") else dict(request.data)
        if not data.get("refresh"):
            data["refresh"] = request.COOKIES.get("unimass_refresh", "")
        if not data.get("refresh"):
            return Response({"detail": "Refresh token required."}, status=status.HTTP_401_UNAUTHORIZED)
        serializer = self.get_serializer(data=data)
        try:
            serializer.is_valid(raise_exception=True)
        except TokenError as e:
            raise InvalidToken(e.args[0]) from e
        resp = Response({k: v for k, v in serializer.validated_data.items() if k != "refresh"},
                        status=status.HTTP_200_OK)
        _set_token_cookies(resp, serializer.validated_data)
        return resp


class LogoutView(APIView):
    """Blacklist the current refresh token and clear HttpOnly auth cookies."""
    permission_classes = []
    authentication_classes = []

    def post(self, request):
        raw = request.COOKIES.get("unimass_refresh") or request.data.get("refresh")
        if raw:
            serializer = TokenBlacklistSerializer(data={"refresh": raw})
            try:
                serializer.is_valid(raise_exception=True)
            except Exception:
                pass  # already-expired/invalid refresh cookies are still cleared
        resp = Response({"detail": "Logged out."})
        resp.delete_cookie("unimass_access", path="/")
        resp.delete_cookie("unimass_refresh", path="/")
        return resp


class SessionsView(APIView):
    """List outstanding refresh-token sessions for the signed-in user."""

    def get(self, request):
        from rest_framework_simplejwt.exceptions import TokenError
        from rest_framework_simplejwt.token_blacklist.models import OutstandingToken
        from rest_framework_simplejwt.tokens import RefreshToken
        current_jti = None
        raw = request.COOKIES.get("unimass_refresh")
        if raw:
            try:
                current_jti = RefreshToken(raw)["jti"]
            except (TokenError, KeyError):
                current_jti = None
        rows = []
        for token in OutstandingToken.objects.filter(user=request.user, blacklistedtoken__isnull=True, expires_at__gt=timezone.now()).order_by("-created_at")[:20]:
            rows.append({
                "id": token.id,
                "created_at": token.created_at,
                "expires_at": token.expires_at,
                "current": token.jti == current_jti,
            })
        return Response({"results": rows, "count": len(rows)})


class RevokeAllSessionsView(APIView):
    """Sign out every browser/device by blacklisting all outstanding refresh tokens."""
    throttle_scope = "auth"

    def post(self, request):
        from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
        count = 0
        for token in OutstandingToken.objects.filter(user=request.user):
            _, created = BlacklistedToken.objects.get_or_create(token=token)
            count += int(created)
        log(request.user, "SESSIONS_REVOKED", "accounts.User", request.user.pk, after={"count": count})
        resp = Response({"detail": "All sessions signed out.", "count": count})
        resp.delete_cookie("unimass_access", path="/")
        resp.delete_cookie("unimass_refresh", path="/")
        return resp


class ChangePasswordView(APIView):
    """Change the current user's password and revoke existing refresh sessions."""
    throttle_scope = "auth"

    def post(self, request):
        current = request.data.get("current_password") or ""
        new = request.data.get("new_password") or ""
        if not request.user.check_password(current):
            return Response({"detail": "Current password is incorrect."}, status=400)
        if len(new) < 8:
            return Response({"detail": "New password must be at least 8 characters."}, status=400)
        if new == current:
            return Response({"detail": "New password must be different from the current password."}, status=400)
        request.user.set_password(new)
        request.user.save(update_fields=["password"])
        # Password changes invalidate every outstanding refresh token, including
        # the current browser session. The user signs in again with the new secret.
        from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken
        for token in OutstandingToken.objects.filter(user=request.user):
            BlacklistedToken.objects.get_or_create(token=token)
        log(request.user, "PASSWORD_CHANGE", "accounts.User", request.user.pk, after={"sessions_revoked": True})
        return Response({"detail": "Password changed. Please sign in again."})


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
