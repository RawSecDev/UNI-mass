from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.people.models import Employee

from .models import AccountClaimRequest, ClaimStatus, OTPChallenge
from .serializers import ClaimStartSerializer, ClaimVerifySerializer, UserSerializer

User = get_user_model()


class MeView(APIView):
    def get(self, request):
        return Response(UserSerializer(request.user).data)


class ClaimStartView(APIView):
    """Step 1: match master employee record, send OTP."""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        s = ClaimStartSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data

        employee = Employee.objects.filter(p_no=d["p_no"], is_active=True).first()
        claim = AccountClaimRequest.objects.create(
            p_no=d["p_no"], cnic=d["cnic"], email=d["email"],
            ip_address=request.META.get("REMOTE_ADDR"),
        )

        if not employee or (employee.cnic and employee.cnic != d["cnic"]):
            claim.status = ClaimStatus.REJECTED
            claim.rejection_reason = "No matching employee record."
            claim.save(update_fields=["status", "rejection_reason"])
            return Response(
                {"detail": "No employee record matches the provided P.No/CNIC."},
                status=status.HTTP_404_NOT_FOUND,
            )
        if employee.user_id:
            claim.status = ClaimStatus.REJECTED
            claim.rejection_reason = "Account already claimed."
            claim.save(update_fields=["status", "rejection_reason"])
            return Response({"detail": "This employee record is already claimed."}, status=409)

        otp = OTPChallenge.issue(claim)
        target = employee.official_email or d["email"]
        send_mail(
            "UNI-MASS account verification code",
            f"Your verification code is {otp.code} (valid 10 minutes).",
            None, [target], fail_silently=True,
        )
        claim.status = ClaimStatus.OTP_SENT
        claim.save(update_fields=["status"])
        return Response({"claim_id": str(claim.id), "sent_to": target[:3] + "***"})


class ClaimVerifyView(APIView):
    """Step 2: verify OTP, create account linked to employee."""
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        s = ClaimVerifySerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data

        claim = AccountClaimRequest.objects.filter(id=d["claim_id"]).first()
        if not claim or claim.status != ClaimStatus.OTP_SENT:
            return Response({"detail": "Invalid claim."}, status=400)

        otp = claim.otps.filter(consumed=False).order_by("-created_at").first()
        if not otp or not otp.valid or otp.code != d["code"]:
            claim.attempts += 1
            claim.save(update_fields=["attempts"])
            return Response({"detail": "Invalid or expired code."}, status=400)

        employee = Employee.objects.get(p_no=claim.p_no)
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
