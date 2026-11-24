import hashlib

from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models

from apps.core.models import TimeStampedModel


def private_upload_to(instance, filename):
    return f"evidence/{instance.file_id}/{filename}"


class EvidenceFile(TimeStampedModel):
    """Private files only — never served at a public URL."""
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL
    )
    original_name = models.CharField(max_length=300)
    mime_type = models.CharField(max_length=120, blank=True)
    size_bytes = models.PositiveBigIntegerField(default=0)
    is_locked = models.BooleanField(default=False)

    def __str__(self):
        return self.original_name


class EvidenceVersion(TimeStampedModel):
    file = models.ForeignKey(EvidenceFile, on_delete=models.CASCADE, related_name="versions")
    blob = models.FileField(upload_to=private_upload_to)
    sha256 = models.CharField(max_length=64, blank=True)
    prev_hash = models.CharField(max_length=64, blank=True)  # hash chain
    note = models.CharField(max_length=300, blank=True)

    def save(self, *args, **kwargs):
        if self.blob and not self.sha256:
            self.blob.seek(0)
            self.sha256 = hashlib.sha256(self.blob.read()).hexdigest()
            self.blob.seek(0)
            last = self.file.versions.order_by("-created_at").first()
            self.prev_hash = last.sha256 if last else ""
        super().save(*args, **kwargs)


class EvidenceLink(TimeStampedModel):
    """Tag a file — or an external URL — to the record it supports."""
    file = models.ForeignKey(EvidenceFile, on_delete=models.CASCADE, related_name="links",
                             null=True, blank=True)
    url = models.URLField(max_length=500, blank=True)  # external evidence (DOI, LMS, journal page…)
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.CharField(max_length=64)
    record = GenericForeignKey("content_type", "object_id")
    label = models.CharField(max_length=120, blank=True)
