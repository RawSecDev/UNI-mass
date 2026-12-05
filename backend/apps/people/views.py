from django.db.models import Q
from django.utils import timezone
from rest_framework import decorators, permissions, response, status, viewsets

from apps.audit.services import log

from .models import Employee, ProfileChangeRequest
from .serializers import (
    EmployeePublicSerializer, EmployeeSerializer, ProfileChangeRequestSerializer,
    SelfEditSerializer,
)

REQUIRED_CORE_FIELDS = (
    "date_of_birth", "cnic", "official_email", "cell",
)


def profile_completeness(employee):
    """Real completeness: required core fields + at least one qualification
    and one experience row. Returns (percent, missing[])."""
    missing = [f for f in REQUIRED_CORE_FIELDS if not getattr(employee, f, None)]
    if not employee.qualifications.exists():
        missing.append("qualifications")
    if not employee.experiences.exists():
        missing.append("experiences")
    total = len(REQUIRED_CORE_FIELDS) + 2
    done = total - len(missing)
    return round(done / total * 100), missing


def _is_staff_or_registrar(user):
    return user.is_staff or user.roles.filter(role__in=("REGISTRAR", "ADMIN")).exists()


def _jurisdiction_employee_filter(user):
    """Org-scope a user can inspect, from their current authority posts:
    DEAN-kind posts -> whole faculty; other posts -> own org unit + children.
    Returns a Q() or None when the user holds no posts."""
    from apps.org.models import AuthorityAssignment
    posts = AuthorityAssignment.objects.filter(
        user=user, end_date__isnull=True).select_related("post__org_unit")
    q = Q()
    for a in posts:
        ou = a.post.org_unit
        if not ou:
            continue
        if a.post.kind == "DEAN" and ou.faculty_id:
            q |= Q(faculty_id=ou.faculty_id)
        else:
            q |= Q(org_unit_id=ou.id) | Q(org_unit__parent_id=ou.id)
    return q if q else None


class EmployeeViewSet(viewsets.ModelViewSet):
    queryset = Employee.objects.select_related("org_unit", "faculty", "user").order_by("p_no")
    serializer_class = EmployeeSerializer
    search_fields = ("p_no", "full_name", "official_email")
    filterset_fields = ("designation", "appointment_type", "org_unit", "faculty", "is_active")

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        if _is_staff_or_registrar(user):
            return qs
        # university-wide mandates see everyone
        if user.roles.filter(role__in=("VC", "ORIC")).exists():
            return qs
        # post holders see their jurisdiction (dept for HoD, faculty for Dean)
        jq = _jurisdiction_employee_filter(user)
        if jq is not None:
            return qs.filter(jq)
        # everyone else may only ever see their own record
        return qs.filter(user=user)

    def get_serializer_class(self):
        user = self.request.user
        if self.action in ("list", "retrieve") and not _is_staff_or_registrar(user):
            return EmployeePublicSerializer
        return EmployeeSerializer

    def _deny_unless_staff(self):
        if not _is_staff_or_registrar(self.request.user):
            return response.Response(
                {"detail": "Master employee records are HR-managed. "
                           "Request changes via /me/request_change."},
                status=status.HTTP_403_FORBIDDEN)
        return None

    def create(self, request, *a, **kw):
        return self._deny_unless_staff() or super().create(request, *a, **kw)

    def update(self, request, *a, **kw):
        return self._deny_unless_staff() or super().update(request, *a, **kw)

    def partial_update(self, request, *a, **kw):
        return self._deny_unless_staff() or super().partial_update(request, *a, **kw)

    def destroy(self, request, *a, **kw):
        return self._deny_unless_staff() or super().destroy(request, *a, **kw)

    def retrieve(self, request, *a, **kw):
        obj = self.get_object()
        # PII access logging: viewing someone else's record is auditable
        if obj.user_id != request.user.id:
            log(request.user, "EMPLOYEE_VIEWED", "EMPLOYEE", str(obj.pk),
                ip=request.META.get("REMOTE_ADDR"))
        return super().retrieve(request, *a, **kw)

    @decorators.action(detail=False, methods=["get", "patch"])
    def me(self, request):
        employee = Employee.objects.filter(user=request.user).first()
        if not employee:
            return response.Response({"detail": "No employee record linked."}, status=404)
        if request.method == "PATCH":
            s = SelfEditSerializer(employee, data=request.data, partial=True)
            s.is_valid(raise_exception=True)
            s.save()
            log(request.user, "EMPLOYEE_SELF_EDIT", "EMPLOYEE", str(employee.pk),
                after=s.validated_data, ip=request.META.get("REMOTE_ADDR"))
        data = EmployeeSerializer(employee).data
        pct, missing = profile_completeness(employee)
        data["completeness"] = {"percent": pct, "missing": missing}
        data["qualifications"] = [
            {"id": q.pk, "degree": q.degree, "field": q.field, "institute": q.institute,
             "country": q.country, "year": q.year, "grade": q.grade}
            for q in employee.qualifications.all()
        ]
        data["experiences"] = [
            {"id": x.pk, "organization": x.organization, "post": x.post,
             "from_date": x.from_date, "to_date": x.to_date}
            for x in employee.experiences.all()
        ]
        return response.Response(data)

    def _my_employee(self, request):
        employee = Employee.objects.filter(user=request.user).first()
        if not employee:
            return None, response.Response(
                {"detail": "No employee record linked."}, status=404)
        return employee, None

    @decorators.action(detail=False, methods=["get"], url_path="me/cv")
    def my_cv(self, request):
        employee, err = self._my_employee(request)
        if err:
            return err
        cv_format = request.GET.get("cv_format", "academic")
        output = request.GET.get("output", "pdf")
        if cv_format not in ("academic", "compact", "dossier"):
            return response.Response({"detail": "cv_format must be academic, compact or dossier."}, status=400)
        if output not in ("html", "pdf", "docx"):
            return response.Response({"detail": "output must be html, pdf or docx."}, status=400)
        from apps.core.reporting import faculty_cv_output_response
        return faculty_cv_output_response(employee, cv_format, output)

    @decorators.action(detail=False, methods=["post", "delete"], url_path="me/qualifications")
    def my_qualifications(self, request):
        employee, err = self._my_employee(request)
        if err:
            return err
        from .models import Qualification
        if request.method == "DELETE":
            Qualification.objects.filter(
                pk=request.data.get("id"), employee=employee).delete()
            return response.Response({"detail": "Removed."})
        Qualification.objects.create(
            employee=employee,
            degree=str(request.data.get("degree", ""))[:150],
            field=str(request.data.get("field", ""))[:150],
            institute=str(request.data.get("institute", ""))[:200],
            country=str(request.data.get("country", ""))[:80],
            year=request.data.get("year") or None,
            grade=str(request.data.get("grade", ""))[:40],
        )
        return response.Response({"detail": "Added."}, status=status.HTTP_201_CREATED)

    @decorators.action(detail=False, methods=["post", "delete"], url_path="me/experiences")
    def my_experiences(self, request):
        employee, err = self._my_employee(request)
        if err:
            return err
        from .models import Experience
        if request.method == "DELETE":
            Experience.objects.filter(
                pk=request.data.get("id"), employee=employee).delete()
            return response.Response({"detail": "Removed."})
        Experience.objects.create(
            employee=employee,
            organization=str(request.data.get("organization", ""))[:200],
            post=str(request.data.get("post", ""))[:150],
            from_date=request.data.get("from_date") or None,
            to_date=request.data.get("to_date") or None,
        )
        return response.Response({"detail": "Added."}, status=status.HTTP_201_CREATED)

    @decorators.action(detail=False, methods=["post"], url_path="me/request_change")
    def request_change(self, request):
        employee = Employee.objects.filter(user=request.user).first()
        if not employee:
            return response.Response({"detail": "No employee record linked."}, status=404)
        field = request.data.get("field", "")
        if field in ("personal_email", "cell") or not hasattr(Employee, field):
            return response.Response(
                {"detail": f"'{field}' is not a master-managed field."}, status=400)
        cr = ProfileChangeRequest.objects.create(
            employee=employee, field=field,
            old_value=str(getattr(employee, field, "") or ""),
            new_value=str(request.data.get("new_value", "")),
            reason=str(request.data.get("reason", "")),
        )
        log(request.user, "CHANGE_REQUESTED", "EMPLOYEE", str(employee.pk),
            after={"field": field, "new_value": cr.new_value},
            ip=request.META.get("REMOTE_ADDR"))
        return response.Response(
            ProfileChangeRequestSerializer(cr).data, status=status.HTTP_201_CREATED)

    @decorators.action(detail=False, methods=["get"])
    def change_requests(self, request):
        if _is_staff_or_registrar(request.user):
            qs = ProfileChangeRequest.objects.select_related("employee", "decided_by")
        else:
            qs = ProfileChangeRequest.objects.filter(employee__user=request.user)
        pending = request.query_params.get("pending")
        if pending == "1":
            qs = qs.filter(approved__isnull=True)
        return response.Response(
            ProfileChangeRequestSerializer(qs.order_by("-created_at")[:200], many=True).data)


class ChangeRequestViewSet(viewsets.ReadOnlyModelViewSet):
    """HR/Registrar queue for master-field change decisions."""
    serializer_class = ProfileChangeRequestSerializer

    def get_queryset(self):
        qs = ProfileChangeRequest.objects.select_related(
            "employee", "decided_by").order_by("-created_at")
        if _is_staff_or_registrar(self.request.user):
            return qs
        return qs.filter(employee__user=self.request.user)

    @decorators.action(detail=True, methods=["post"])
    def decide(self, request, pk=None):
        if not _is_staff_or_registrar(request.user):
            return response.Response({"detail": "HR/Registrar only."}, status=403)
        cr = ProfileChangeRequest.objects.filter(pk=pk, approved__isnull=True).first()
        if not cr:
            return response.Response({"detail": "No pending change request."}, status=404)
        approve = bool(request.data.get("approve"))
        cr.approved = approve
        cr.decided_by = request.user
        cr.decided_at = timezone.now()
        cr.save(update_fields=["approved", "decided_by", "decided_at"])
        if approve:
            emp = cr.employee
            setattr(emp, cr.field, cr.new_value)
            emp.save(update_fields=[cr.field])
        log(request.user, f"CHANGE_{'APPROVED' if approve else 'REJECTED'}",
            "EMPLOYEE", str(cr.employee_id),
            after={"field": cr.field, "new_value": cr.new_value},
            ip=request.META.get("REMOTE_ADDR"))
        from apps.notifications.services import notify
        owner = cr.employee.user
        if owner:
            notify(owner, "PROFILE_CHANGE",
                   f"Profile change {'approved' if approve else 'rejected'}",
                   f"{cr.field}: {'set to ' + cr.new_value if approve else cr.reason}",
                   link="/profile")
        return response.Response(ProfileChangeRequestSerializer(cr).data)
