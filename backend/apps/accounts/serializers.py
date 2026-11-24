from rest_framework import serializers

from .models import AccountClaimRequest, AttendanceRecord, OTPChallenge, User, UserRole


class UserSerializer(serializers.ModelSerializer):
    roles = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id", "username", "email", "first_name", "last_name",
            "p_no", "phone", "totp_enabled", "roles",
        ]
        read_only_fields = fields

    def get_roles(self, obj):
        return [
            {"role": r.role, "scope": r.scope, "org_unit": str(r.org_unit_id) if r.org_unit_id else None}
            for r in obj.roles.all()
        ]


class ClaimStartSerializer(serializers.Serializer):
    p_no = serializers.CharField(max_length=20)
    cnic = serializers.CharField(max_length=15)
    email = serializers.EmailField()


class ClaimVerifySerializer(serializers.Serializer):
    claim_id = serializers.UUIDField()
    code = serializers.CharField(max_length=8)
    password = serializers.CharField(min_length=8, write_only=True)


class AttendanceSerializer(serializers.ModelSerializer):
    duty_end = serializers.DateTimeField(read_only=True)

    class Meta:
        model = AttendanceRecord
        fields = ("id", "date", "check_in", "check_out", "duty_end", "note")
        read_only_fields = fields
