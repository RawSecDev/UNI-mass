from django.contrib import admin

from .models import (
    CycleDeadline, EvaluationCycle, GradeBand, IncrementRule, PenPicture,
    ReopenRequest, SAR, SARGrievance, SARPerformanceYear, SARSnapshot, SARValue,
)


class DeadlineInline(admin.TabularInline):
    model = CycleDeadline
    extra = 0


@admin.register(EvaluationCycle)
class CycleAdmin(admin.ModelAdmin):
    inlines = [DeadlineInline]
    list_display = ("name", "period_from", "period_to", "status")


@admin.register(SAR)
class SARAdmin(admin.ModelAdmin):
    list_display = ("cycle", "employee", "status", "total_verified", "grade_label", "version")
    list_filter = ("status", "cycle")


admin.site.register([
    GradeBand, IncrementRule, SARValue, PenPicture, SARSnapshot,
    ReopenRequest, SARPerformanceYear, SARGrievance,
])
