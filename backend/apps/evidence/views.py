from django.contrib.contenttypes.models import ContentType
from django.http import FileResponse, Http404
from rest_framework import decorators, parsers, response, status, viewsets

from .models import EvidenceFile, EvidenceLink, EvidenceVersion
from .serializers import EvidenceFileSerializer

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
ALLOWED_MIME = {
    "application/pdf", "image/jpeg", "image/png", "image/webp",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.ms-excel",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "text/plain", "text/csv", "application/zip",
}


def sniff_upload_type(blob):
    """Small magic-byte classifier for the allow-listed formats. Client-supplied
    Content-Type is metadata, not proof."""
    pos = blob.tell() if hasattr(blob, "tell") else None
    head = blob.read(520)
    if pos is not None and hasattr(blob, "seek"):
        blob.seek(pos)
    if head.startswith(b"%PDF-"):
        return "application/pdf"
    if head.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if head.startswith(b"RIFF") and head[8:12] == b"WEBP":
        return "image/webp"
    if head.startswith(b"PK\x03\x04"):
        return "application/zip-or-ooxml"
    if head.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
        return "application/ole"
    if b"\x00" not in head:
        try:
            head.decode("utf-8")
            return "text/plain"
        except UnicodeDecodeError:
            pass
    return "application/octet-stream"


def validate_upload(blob):
    """Shared size/type gate for every file-intake endpoint. Returns an
    error string or None."""
    if blob.size > MAX_UPLOAD_BYTES:
        return (f"File too large ({blob.size} bytes — "
                f"max {MAX_UPLOAD_BYTES // (1024 * 1024)} MB).")
    declared = blob.content_type or ""
    if declared and declared not in ALLOWED_MIME:
        return f"File type '{declared}' is not allowed."
    sniffed = sniff_upload_type(blob)
    compatible = (
        sniffed == declared
        or (sniffed == "application/zip-or-ooxml" and declared in {
            "application/zip",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"})
        or (sniffed == "application/ole" and declared in {"application/msword", "application/vnd.ms-excel"})
        or (sniffed == "text/plain" and declared in {"text/plain", "text/csv"})
    )
    if declared and not compatible:
        return f"File content does not match declared type '{declared}'."
    if not declared and sniffed == "application/octet-stream":
        return "Could not determine a safe file type."
    return None


def _tenant_admin(user):
    """Business tenant administration — deliberately separate from Django is_staff."""
    return user.roles.filter(role__in=("ADMIN", "REGISTRAR")).exists()


def _can_view(user, ev_file):
    """Private file ACL: owner, tenant admin/registrar, ORIC office (ORIC-linked
    institutional evidence only), or an authority holding a task on the linked SAR."""
    if _tenant_admin(user) or ev_file.owner_id == user.id:
        return True
    if user.roles.filter(role="ORIC").exists():
        # ORIC verifies institutional activity records, not SAR-only personal evidence.
        return ev_file.links.select_related("content_type").filter(content_type__app_label="oric").exists()
    from apps.workflow.models import TaskStatus, WorkflowTask
    for link in ev_file.links.select_related("content_type"):
        try:
            record = link.record
        except Exception:
            continue
        sar = getattr(record, "sar", None)  # SARValue -> SAR
        if sar is not None and getattr(sar, "workflow_instance_id", None):
            if WorkflowTask.objects.filter(
                instance_id=sar.workflow_instance_id,
                assignee=user, status=TaskStatus.PENDING,
            ).exists():
                return True
    return False


class EvidenceFileViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = EvidenceFileSerializer
    parser_classes = [parsers.MultiPartParser, parsers.FormParser, parsers.JSONParser]

    def get_queryset(self):
        qs = EvidenceFile.objects.prefetch_related("versions", "links")
        if _tenant_admin(self.request.user):
            return qs
        return qs.filter(owner=self.request.user)

    @decorators.action(detail=False, methods=["post"], parser_classes=[parsers.MultiPartParser])
    def upload(self, request):
        blob = request.FILES.get("file")
        if not blob:
            return response.Response({"detail": "file is required."}, status=400)
        if err := validate_upload(blob):
            return response.Response({"detail": err}, status=400)
        note = request.data.get("note", "")
        f = EvidenceFile.objects.create(
            owner=request.user,
            original_name=blob.name,
            mime_type=blob.content_type or "",
            size_bytes=blob.size,
        )
        EvidenceVersion.objects.create(file=f, blob=blob, note=note)
        return response.Response(EvidenceFileSerializer(f).data, status=status.HTTP_201_CREATED)

    @decorators.action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        # bypass owner-scoped queryset — ACL decides
        f = EvidenceFile.objects.filter(pk=pk).first()
        if not f or not _can_view(request.user, f):
            raise Http404
        v = f.versions.order_by("-created_at").first()
        if not v:
            raise Http404
        return FileResponse(
            v.blob.open("rb"), as_attachment=True, filename=f.original_name,
            content_type=f.mime_type or "application/octet-stream",
        )

    @decorators.action(detail=True, methods=["post"])
    def link(self, request, pk=None):
        """Attach this file to a record: {model: 'sar.SARValue', object_id, label}."""
        f = self.get_object()
        model_name = request.data.get("model", "")
        object_id = request.data.get("object_id")
        label = request.data.get("label", "")
        try:
            ct = ContentType.objects.get(model=model_name.split(".")[-1].lower())
        except ContentType.DoesNotExist:
            return response.Response({"detail": f"Unknown model '{model_name}'."}, status=400)
        try:
            record = ct.get_object_for_this_type(pk=object_id)
        except Exception:
            return response.Response({"detail": "Link target not found."}, status=400)
        if not _tenant_admin(request.user):
            # caller may only link files to records they own
            sar = getattr(record, "sar", None)
            emp = getattr(sar if sar is not None else record, "employee", None)
            if getattr(emp, "user_id", None) != request.user.id:
                return response.Response(
                    {"detail": "You can only link evidence to your own records."},
                    status=403)
        EvidenceLink.objects.create(file=f, content_type=ct, object_id=str(object_id), label=label)
        fresh = EvidenceFile.objects.prefetch_related("versions", "links").get(pk=f.pk)
        return response.Response(EvidenceFileSerializer(fresh).data)
