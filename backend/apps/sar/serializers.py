from rest_framework import serializers

from apps.forms.models import FormParameter, FormSection, FormTemplate

from .models import EvaluationCycle, SAR, SARValue


class CycleSerializer(serializers.ModelSerializer):
    class Meta:
        model = EvaluationCycle
        fields = "__all__"


class ParameterSerializer(serializers.ModelSerializer):
    class Meta:
        model = FormParameter
        fields = "__all__"


class SectionSerializer(serializers.ModelSerializer):
    parameters = ParameterSerializer(many=True, read_only=True)
    group_meta = serializers.SerializerMethodField()

    class Meta:
        model = FormSection
        fields = "__all__"

    def get_group_meta(self, obj):
        """Sub-section bands (A1/A2, F1–F4, G1–G3) — the paper's own parts."""
        from apps.sar import template2026 as T
        return T.SECTION_GROUPS.get(obj.key, {})


class TemplateSerializer(serializers.ModelSerializer):
    sections = SectionSerializer(many=True, read_only=True)

    class Meta:
        model = FormTemplate
        fields = "__all__"


def pen_picture_mode(employee):
    """Proforma delegation rule for Category G.
    Professors: VC writes all 10 marks. Associate professors: normally HoD G1
    + Dean G2, but when the HoD is also an Associate Professor the Dean writes
    both G1 and G2."""
    if employee.designation == "PROFESSOR":
        return "VC_ALL"
    if employee.designation == "ASSOC_PROF" and employee.org_unit_id:
        from apps.org.models import AuthorityAssignment
        from apps.people.models import Employee
        holder = AuthorityAssignment.objects.filter(
            post__kind="HOD", post__org_unit=employee.org_unit, end_date__isnull=True,
        ).select_related("user").first()
        hod_emp = Employee.objects.filter(user=holder.user).first() if holder else None
        if hod_emp and hod_emp.designation == "ASSOC_PROF":
            return "DEAN_G1_G2"
    return "STANDARD"


class SARValueSerializer(serializers.ModelSerializer):
    evidence = serializers.SerializerMethodField()

    class Meta:
        model = SARValue
        fields = "__all__"

    def get_evidence(self, obj):
        if not hasattr(obj, "links"):
            return []
        out = []
        for l in obj.links.select_related("file"):
            if l.file_id:
                out.append({
                    "id": str(l.id), "file_id": str(l.file_id), "name": l.file.original_name,
                    "sha256": l.file.versions.order_by("-created_at")
                              .values_list("sha256", flat=True).first(),
                })
            elif l.url:
                out.append({"id": str(l.id), "url": l.url, "label": l.label or l.url})
        return out


class SARValueInputSerializer(serializers.Serializer):
    parameter = serializers.UUIDField()
    number = serializers.DecimalField(max_digits=10, decimal_places=2, required=False, allow_null=True)
    amount_million = serializers.DecimalField(max_digits=10, decimal_places=3, required=False, allow_null=True)
    option_value = serializers.CharField(required=False, allow_blank=True)
    text = serializers.CharField(required=False, allow_blank=True)
    rows = serializers.ListField(required=False)


class SARSerializer(serializers.ModelSerializer):
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    p_no = serializers.CharField(source="employee.p_no", read_only=True)
    employee_designation = serializers.CharField(
        source="employee.designation", read_only=True)
    employee_dept = serializers.CharField(
        source="employee.org_unit.name", read_only=True)
    employee_faculty = serializers.CharField(
        source="employee.faculty.name", read_only=True)
    appointment_type = serializers.CharField(
        source="employee.appointment_type", read_only=True)
    cycle_name = serializers.CharField(source="cycle.name", read_only=True)
    template = TemplateSerializer(source="cycle.template", read_only=True)
    values = SARValueSerializer(many=True, read_only=True)
    breakdown = serializers.SerializerMethodField()
    track = serializers.SerializerMethodField()
    pen_picture_mode = serializers.SerializerMethodField()
    year_in_current_designation = serializers.SerializerMethodField()

    class Meta:
        model = SAR
        fields = "__all__"

    def get_breakdown(self, obj):
        # skip on list calls — score_sar per row is an N+1 hot spot
        view = self.context.get("view")
        if view is not None and view.action == "list":
            return None
        from .engine import score_sar
        return score_sar(obj)

    def get_pen_picture_mode(self, obj):
        return pen_picture_mode(obj.employee)

    def get_year_in_current_designation(self, obj):
        from .engine import current_designation_year
        return current_designation_year(obj.employee)

    def get_track(self, obj):
        """Last-5-year performance track (locked SARs + legacy import)."""
        return list(
            obj.employee.sar_track.order_by("-year")[:5]
            .values("year", "total_marks", "source")
        )
