from django.contrib.auth import get_user_model
from rest_framework import serializers

from apps.accounts.permissions import is_tenant_admin

from .models import CalendarEvent, EventScope


class CalendarEventSerializer(serializers.ModelSerializer):
    owner_name = serializers.CharField(source="owner.get_full_name", read_only=True)
    attendee_ids = serializers.PrimaryKeyRelatedField(
        source="attendees", many=True, required=False,
        queryset=get_user_model().objects.all(),
    )

    class Meta:
        model = CalendarEvent
        fields = (
            "id", "kind", "scope", "title", "description", "location",
            "start", "end", "all_day", "org_unit", "faculty",
            "owner", "owner_name", "attendee_ids",
        )
        read_only_fields = ("id", "owner", "owner_name")

    def validate(self, attrs):
        start = attrs.get("start", getattr(self.instance, "start", None))
        end = attrs.get("end", getattr(self.instance, "end", None))
        if start and end and end < start:
            raise serializers.ValidationError({"end": "End must be after start."})
        scope = attrs.get("scope", getattr(self.instance, "scope", EventScope.PERSONAL))
        user = self.context["request"].user
        if scope == EventScope.UNIVERSITY:
            authoritative = is_tenant_admin(user) or user.roles.exclude(role="FACULTY").exists()
            if not authoritative:
                raise serializers.ValidationError(
                    {"scope": "Only authorities can publish university-wide events."})
        elif scope in (EventScope.DEPARTMENT, EventScope.FACULTY):
            from apps.people.models import Employee
            emp = Employee.objects.filter(user=user).first()
            if not emp:
                raise serializers.ValidationError(
                    {"scope": "No employee record — cannot publish org-scoped events."})
        return attrs

    def create(self, validated):
        request = self.context["request"]
        validated["owner"] = request.user
        attendees = validated.pop("attendees", [])
        scope = validated.get("scope")
        from apps.people.models import Employee
        emp = Employee.objects.filter(user=request.user).first()
        if scope == EventScope.DEPARTMENT and not validated.get("org_unit") and emp:
            validated["org_unit"] = emp.org_unit
        if scope == EventScope.FACULTY and not validated.get("faculty") and emp:
            validated["faculty"] = emp.faculty
        ev = super().create(validated)
        if attendees:
            ev.attendees.set(attendees)
        return ev
