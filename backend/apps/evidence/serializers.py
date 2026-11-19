from rest_framework import serializers

from .models import EvidenceFile, EvidenceLink, EvidenceVersion


class EvidenceVersionSerializer(serializers.ModelSerializer):
    class Meta:
        model = EvidenceVersion
        fields = ["id", "sha256", "note", "created_at"]


class EvidenceLinkSerializer(serializers.ModelSerializer):
    class Meta:
        model = EvidenceLink
        fields = ["id", "content_type", "object_id", "label", "created_at"]


class EvidenceFileSerializer(serializers.ModelSerializer):
    versions = EvidenceVersionSerializer(many=True, read_only=True)
    links = EvidenceLinkSerializer(many=True, read_only=True)

    class Meta:
        model = EvidenceFile
        fields = [
            "id", "original_name", "mime_type", "size_bytes",
            "is_locked", "created_at", "versions", "links",
        ]
