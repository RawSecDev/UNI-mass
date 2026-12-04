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


def validate_upload(blob):
    """Shared size/type gate for every file-intake endpoint. Returns an
    error string or None."""
    if blob.size > MAX_UPLOAD_BYTES:
        return (f"File too large ({blob.size} bytes — "
                f"max {MAX_UPLOAD_BYTES // (1024 * 1024)} MB).")
    if blob.content_type and blob.content_type not in ALLOWED_MIME:
        return f"File type '{blob.content_type}' is not allowed."
    return None


def _can_view(user, ev_file):
    """Private file ACL: owner, staff, ORIC office (linked institutional
    evidence only), or an authority holding a task on the linked SAR."""
    if user.is_staff or ev_file.owner_id == user.id:
        return True
    if user.roles.filter(role="ORIC").exists():
        return ev_file.links.exists()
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
        if self.request.user.is_staff:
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
        if not request.user.is_staff:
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
