from decimal import Decimal

from rest_framework import serializers


class ActivitySerializer(serializers.ModelSerializer):
    """Shared shape for every ORIC activity register."""
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    p_no = serializers.CharField(source="employee.p_no", read_only=True)

    def validate(self, attrs):
        attrs = super().validate(attrs)
        model = self.Meta.model
        if model.__name__ == "ConsultancyAgreement":
            amount = attrs.get(
                "amount_million",
                getattr(self.instance, "amount_million", Decimal("0")) if self.instance else Decimal("0"),
            )
            if amount is not None and Decimal(str(amount)) < Decimal("0.5"):
                raise serializers.ValidationError(
                    {"amount_million": "Consultancy/testing service must be at least 0.5 million Rs to count."}
                )
        if model.__name__ == "Publication":
            pub_type = attrs.get("pub_type", getattr(self.instance, "pub_type", "") if self.instance else "")
            if pub_type:
                from apps.core.models import Term
                if not Term.objects.filter(vocabulary__code="publication_type", code=pub_type, active=True).exists():
                    raise serializers.ValidationError({"pub_type": "Unknown publication_type vocabulary term."})
        if model.__name__ == "Supervision" and attrs.get("student_article"):
            article = attrs["student_article"]
            if not article.issn:
                raise serializers.ValidationError(
                    {"student_article": "The linked student article must have an ISSN."}
                )
            employee = attrs.get("employee") or getattr(self.instance, "employee", None)
            if employee and article.employee_id != employee.id:
                raise serializers.ValidationError(
                    {"student_article": "Link an article from your own verified publication register."}
                )
            if article.status != "VERIFIED":
                raise serializers.ValidationError(
                    {"student_article": "The ISSN article must itself be verified before it can support the 2.5-weight claim."}
                )
        return attrs

    class Meta:
        model = None
        fields = "__all__"
        read_only_fields = (
            "status", "rejection_reason", "employee", "verified_by", "verified_at",
            "verifying_office", "verification_note", "claimed_in_a2",
            "verified_payload_hash", "version", "supersedes", "superseded_by",
        )


def build_serializer(model):
    return type(f"{model.__name__}Serializer", (ActivitySerializer,), {"Meta": type("Meta", (), {"model": model, "fields": "__all__", "read_only_fields": (
        "status", "rejection_reason", "employee", "verified_by", "verified_at",
        "verifying_office", "verification_note", "claimed_in_a2",
            "verified_payload_hash", "version", "supersedes", "superseded_by",
    )})})
