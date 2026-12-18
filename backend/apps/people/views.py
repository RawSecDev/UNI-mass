from django.conf import settings
from django.db import models, transaction
from django.db.models import Q
from django.utils import timezone
from django.utils.dateparse import parse_date
from rest_framework import decorators, response, status, views, viewsets

from apps.accounts.permissions import is_tenant_admin
from apps.audit.services import log

from .models import AppointmentType, Designation, Employee, ProfileChangeRequest
from .serializers import (
    EmployeePublicSerializer,
    EmployeeSerializer,
    ProfileChangeRequestSerializer,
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


def _is_tenant_admin(user):
    return is_tenant_admin(user)


def _profile_rows(employee):
    def row_value(value):
        return value.isoformat() if hasattr(value, "isoformat") else value
    return {
        "qualifications": [
            {key: row_value(value) for key, value in {
                "id": str(q.pk), "tenant": str(q.tenant_id or ""), "degree": q.degree, "field": q.field, "institute": q.institute,
                "country": q.country, "year": q.year, "grade": q.grade, "status": q.status,
                "verification_note": q.verification_note,
            }.items()}
            for q in employee.qualifications.all()
        ],
        "experiences": [
            {key: row_value(value) for key, value in {
                "id": str(x.pk), "tenant": str(x.tenant_id or ""), "organization": x.organization, "post": x.post,
                "from_date": x.from_date, "to_date": x.to_date, "status": x.status,
                "verification_note": x.verification_note,
            }.items()}
            for x in employee.experiences.all()
        ],
    }


def _coerce_master_value(employee, field_name, raw):
    field = employee._meta.get_field(field_name)
    value = raw
    if value == "" and field.null:
        return None
    if isinstance(field, models.DateField):
        value = parse_date(str(raw))
        if value is None:
            raise ValueError("expected YYYY-MM-DD")
    elif isinstance(field, models.BooleanField):
        value = str(raw).lower() in ("1", "true", "yes", "on")
    elif isinstance(field, models.IntegerField) and not isinstance(field, models.BooleanField):
        value = int(raw) if raw not in (None, "") else None
    if value is None and not field.null:
        raise ValueError("value cannot be empty")
    return value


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
        if _is_tenant_admin(user):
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
        if self.action == "list" or (self.action == "retrieve" and not _is_tenant_admin(user)):
            return EmployeePublicSerializer
        return EmployeeSerializer

    def _deny_unless_staff(self):
        if not _is_tenant_admin(self.request.user):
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
        serializer = self.get_serializer(obj)
        data = serializer.data.copy()
        if _is_tenant_admin(request.user):
            data.update(_profile_rows(obj))
        return response.Response(data)


    @decorators.action(detail=False, methods=["post"], url_path="create_with_account")
    @transaction.atomic
    def create_with_account(self, request):
        """Development-friendly one-step provisioning: create/link a login and
        employee with minimal data. This is intentionally permissive for the
        current testing phase; tighten mandatory profile fields before production."""
        if not settings.ALLOW_TEST_PROVISIONING:
            return response.Response(
                {"detail": "Flexible test provisioning is disabled. Use the strict invitation/HR provisioning flow."},
                status=403)
        deny = self._deny_unless_staff()
        if deny:
            return deny
        from django.contrib.auth import get_user_model

        from apps.accounts.models import Role, Scope, UserRole
        from apps.core.tenancy import get_current_tenant
        User = get_user_model()
        tenant = get_current_tenant()
        if tenant is None:
            return response.Response(
                {"detail": "Test account provisioning must run inside a university tenant."}, status=400)
        full_name = (request.data.get("full_name") or "").strip()
        if not full_name:
            return response.Response({"detail": "full_name is required."}, status=400)
        email = (request.data.get("email") or request.data.get("official_email") or "").strip().lower()
        p_no = (request.data.get("p_no") or "").strip()
        if not p_no:
            n = Employee.objects.count() + 1
            p_no = f"EMP-{n:03d}"
            while Employee.objects.filter(p_no=p_no).exists():
                n += 1; p_no = f"EMP-{n:03d}"
        if not email:
            email = f"{p_no.lower()}@{tenant.code}.test"
        user = User.objects.filter(email=email).first()
        if user and Employee.objects.filter(user=user).exists():
            return response.Response({"detail": "This email already has a linked employee account."}, status=409)
        if user and user.tenant_id != tenant.id:
            return response.Response({"detail": "Existing login belongs to another tenant."}, status=409)
        from apps.org.models import (
            AuthorityAssignment,
            Faculty,
            OrgUnit,
            Post,
            PostKind,
        )
        role = request.data.get("role") or Role.FACULTY
        # Tenant testing shortcut deliberately excludes PLATFORM_ADMIN: platform-owner
        # accounts cross tenant boundaries and must stay in the owner provisioning flow.
        if role == Role.PLATFORM_ADMIN:
            return response.Response({"detail": "Platform-owner accounts cannot be created from tenant test provisioning."}, status=400)
        if role not in Role.values:
            return response.Response({"detail": "Selected access role is invalid."}, status=400)
        org_unit_id = request.data.get("org_unit") or None
        faculty_id = request.data.get("faculty") or None
        org_unit = None
        if role == Role.ORIC and not org_unit_id:
            org_unit = OrgUnit.objects.filter(code="ORIC").first()
            org_unit_id = str(org_unit.pk) if org_unit else None
        if org_unit_id:
            org_unit = OrgUnit.objects.filter(pk=org_unit_id).first()
            if org_unit is None:
                return response.Response({"detail": "Selected department/unit is invalid."}, status=400)
            if org_unit.faculty_id:
                if faculty_id and str(faculty_id) != str(org_unit.faculty_id):
                    return response.Response({"detail": "Selected department/unit does not belong to the selected faculty."}, status=400)
                faculty_id = org_unit.faculty_id
        if faculty_id and not Faculty.objects.filter(pk=faculty_id).exists():
            return response.Response({"detail": "Selected faculty is invalid."}, status=400)
        designation = request.data.get("designation") or Designation.LECTURER
        appointment_type = request.data.get("appointment_type") or AppointmentType.BPS_REGULAR
        if designation not in Designation.values:
            return response.Response({"detail": "Selected designation is invalid."}, status=400)
        if appointment_type not in AppointmentType.values:
            return response.Response({"detail": "Selected appointment type is invalid."}, status=400)
        post_id = request.data.get("authority_post") or request.data.get("post") or None
        authority_post = None
        if post_id:
            authority_post = Post.objects.filter(pk=post_id).first()
            if authority_post is None:
                return response.Response({"detail": "Selected leadership post is invalid."}, status=400)
            required_role = {
                PostKind.HOD: Role.HOD,
                PostKind.PRINCIPAL: Role.PRINCIPAL,
                PostKind.DEAN: Role.DEAN,
                PostKind.ORIC_HEAD: Role.ORIC,
                PostKind.VC: Role.VC,
            }.get(authority_post.kind)
            if required_role and role != required_role:
                return response.Response({"detail": f"This leadership post requires the {required_role.label} access role."}, status=400)
            if AuthorityAssignment.objects.filter(post=authority_post, end_date__isnull=True).exists():
                return response.Response({"detail": "This leadership post already has an active holder."}, status=409)
        password = request.data.get("password") or "Test@12345"
        if user is None:
            base = email.split("@")[0] or p_no.lower()
            username = base
            n = 1
            while User.objects.filter(username=username).exists():
                n += 1; username = f"{base}{n}"
            user = User.objects.create_user(username, email, password, tenant=tenant, first_name=full_name)
        user.p_no = p_no
        user.save(update_fields=["p_no"])
        employee = Employee.objects.create(
            user=user, p_no=p_no, full_name=full_name,
            designation=designation,
            appointment_type=appointment_type,
            bps_grade=request.data.get("bps_grade") or None,
            org_unit=org_unit,
            faculty_id=faculty_id,
            official_email=email,
            cell=request.data.get("cell", ""),
        )
        scope_by_role = {
            Role.HOD: Scope.DEPARTMENT,
            Role.PRINCIPAL: Scope.CAMPUS,
            Role.DEAN: Scope.FACULTY,
            Role.ORIC: Scope.UNIVERSITY,
            Role.VC: Scope.UNIVERSITY,
            Role.REGISTRAR: Scope.UNIVERSITY,
            Role.ADMIN: Scope.UNIVERSITY,
            Role.AUDITOR: Scope.UNIVERSITY,
            Role.GRIEVANCE: Scope.UNIVERSITY,
        }
        UserRole.objects.get_or_create(
            user=user, role=role, org_unit=authority_post.org_unit if authority_post else employee.org_unit,
            defaults={"scope": scope_by_role.get(role, Scope.SELF), "tenant": tenant},
        )
        if authority_post:
            AuthorityAssignment.objects.create(user=user, post=authority_post, start_date=timezone.localdate())
        log(request.user, "TEST_ACCOUNT_PROVISIONED", "EMPLOYEE", employee.pk,
            after={"email": email, "p_no": p_no, "role": role, "temporary": True},
            ip=request.META.get("REMOTE_ADDR"), tenant=tenant)
        data = EmployeeSerializer(employee).data
        data["login"] = {"email": email, "username": user.username, "password": password}
        if authority_post:
            data["authority_post"] = {"id": str(authority_post.pk), "title": authority_post.title, "kind": authority_post.kind}
        data["temporary_testing_account"] = True
        return response.Response(data, status=201)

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
        data.update(_profile_rows(employee))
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
        resp = faculty_cv_output_response(employee, cv_format, output)
        from apps.audit.services import audit_file_output
        audit_file_output(request, "CV_GENERATE", "people.Employee", employee.pk,
                          resp.content, tenant=employee.tenant,
                          extra={"cv_format": cv_format, "output": output, "subject": "self"})
        return resp

    @decorators.action(detail=False, methods=["post", "delete"], url_path="me/qualifications")
    def my_qualifications(self, request):
        employee, err = self._my_employee(request)
        if err:
            return err
        from .models import Qualification
        if request.method == "DELETE":
            row = Qualification.objects.filter(pk=request.data.get("id"), employee=employee).first()
            if not row:
                return response.Response({"detail": "Not found."}, status=404)
            if row.status not in ("DRAFT", "REJECTED", "QUERIED"):
                return response.Response({"detail": "Verified/claimed profile rows are locked. Use the amendment workflow."}, status=403)
            row.delete()
            return response.Response({"detail": "Removed."})
        degree_type = str(request.data.get("degree_type", ""))[:10]
        if degree_type:
            from apps.core.models import Term
            if not Term.objects.filter(vocabulary__code="degree_type", code=degree_type, active=True).exists():
                return response.Response({"degree_type": ["Unknown degree_type vocabulary term."]}, status=400)
        Qualification.objects.create(
            employee=employee,
            degree=str(request.data.get("degree", ""))[:150],
            field=str(request.data.get("field", ""))[:150],
            institute=str(request.data.get("institute", ""))[:200],
            country=str(request.data.get("country", ""))[:80],
            year=request.data.get("year") or None,
            degree_type=degree_type,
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
            row = Experience.objects.filter(pk=request.data.get("id"), employee=employee).first()
            if not row:
                return response.Response({"detail": "Not found."}, status=404)
            if row.status not in ("DRAFT", "REJECTED", "QUERIED"):
                return response.Response({"detail": "Verified/claimed profile rows are locked. Use the amendment workflow."}, status=403)
            row.delete()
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
        if _is_tenant_admin(request.user):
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
        if self.request.query_params.get("pending") == "1":
            qs = qs.filter(approved__isnull=True)
        if _is_tenant_admin(self.request.user):
            return qs
        return qs.filter(employee__user=self.request.user)

    @decorators.action(detail=True, methods=["post"])
    def decide(self, request, pk=None):
        if not _is_tenant_admin(request.user):
            return response.Response({"detail": "HR/Registrar only."}, status=403)
        cr = ProfileChangeRequest.objects.filter(pk=pk, approved__isnull=True).first()
        if not cr:
            return response.Response({"detail": "No pending change request."}, status=404)
        approve = bool(request.data.get("approve"))
        if approve:
            emp = cr.employee
            try:
                value = _coerce_master_value(emp, cr.field, cr.new_value)
            except (TypeError, ValueError):
                return response.Response(
                    {"detail": f"Requested value for {cr.field} is invalid and cannot be approved."}, status=400)
            setattr(emp, cr.field, value)
            emp.save(update_fields=[cr.field])
        cr.approved = approve
        cr.decided_by = request.user
        cr.decided_at = timezone.now()
        cr.save(update_fields=["approved", "decided_by", "decided_at"])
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


class ProfileRecordLifecycleView(views.APIView):
    """HR lifecycle for qualification/experience/designation/training rows."""

    def _model(self, kind):
        from .models import DesignationHistory, Experience, Qualification, Training
        return {"qualifications": Qualification, "experiences": Experience,
                "designation-history": DesignationHistory, "trainings": Training}.get(kind)

    def post(self, request, kind, pk):
        model = self._model(kind)
        if model is None:
            return response.Response({"detail": "Unknown profile record type."}, status=404)
        obj = model.objects.filter(pk=pk).select_related("employee__user").first()
        if not obj:
            return response.Response({"detail": "Not found."}, status=404)
        action = request.data.get("action")
        staff = _is_tenant_admin(request.user)
        owner = obj.employee.user_id == request.user.id
        if not staff and not (owner and action == "claim"):
            return response.Response({"detail": "Only HR/registrar can verify profile records."}, status=403)
        if owner and not staff and obj.status not in ("DRAFT", "REJECTED", "QUERIED"):
            return response.Response({"detail": "Only draft, rejected or queried records can be submitted."}, status=400)
        note = request.data.get("note", "")
        from django.utils import timezone

        from .models import ProfileVerificationStatus
        if action == "verify":
            obj.verify(request.user, note)
        elif action == "amend":
            if obj.status != ProfileVerificationStatus.VERIFIED:
                return response.Response({"detail": "Only verified records need amendment."}, status=400)
            clone = obj.amendment()
            clone.save()
            obj.status = ProfileVerificationStatus.SUPERSEDED
            obj.superseded_by = clone
            obj.save(update_fields=["status", "superseded_by"])
            log(request.user, "PROFILE_RECORD_AMENDED", model._meta.label, str(obj.pk),
                after={"new_record": str(clone.pk)}, ip=request.META.get("REMOTE_ADDR"))
            return response.Response({"id": str(clone.pk), "status": clone.status}, status=201)
        elif action in ("query", "reject", "claim"):
            obj.status = {"query": ProfileVerificationStatus.QUERIED, "reject": ProfileVerificationStatus.REJECTED,
                          "claim": ProfileVerificationStatus.CLAIMED}[action]
            obj.verification_note = note
            obj.verified_by = request.user if action in ("query", "reject") else None
            obj.verified_at = timezone.now() if action in ("query", "reject") else None
            obj.save()
        else:
            return response.Response({"detail": "action must be verify, amend, query, reject or claim."}, status=400)
        log(request.user, f"PROFILE_RECORD_{action.upper()}", model._meta.label, str(obj.pk),
            after={"status": obj.status}, ip=request.META.get("REMOTE_ADDR"))
        return response.Response({"id": str(obj.pk), "status": obj.status})
