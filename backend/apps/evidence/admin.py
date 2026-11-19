from django.contrib import admin

from .models import EvidenceFile, EvidenceLink, EvidenceVersion


class VersionInline(admin.TabularInline):
    model = EvidenceVersion
    extra = 0
    readonly_fields = ("sha256", "prev_hash")


@admin.register(EvidenceFile)
class FileAdmin(admin.ModelAdmin):
    inlines = [VersionInline]
    list_display = ("original_name", "mime_type", "size_bytes", "is_locked")


admin.site.register(EvidenceLink)
