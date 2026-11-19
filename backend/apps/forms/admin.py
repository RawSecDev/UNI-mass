from django.contrib import admin

from .models import FormParameter, FormSection, FormTemplate


class SectionInline(admin.StackedInline):
    model = FormSection
    extra = 0


class ParameterInline(admin.StackedInline):
    model = FormParameter
    extra = 0


@admin.register(FormTemplate)
class TemplateAdmin(admin.ModelAdmin):
    inlines = [SectionInline]
    list_display = ("name", "doc_type", "version", "is_active")


admin.site.register(FormParameter)
