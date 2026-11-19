from django.contrib import admin

from .models import (
    RoutingRule, WorkflowAction, WorkflowDefinition,
    WorkflowInstance, WorkflowStage, WorkflowTask,
)


class StageInline(admin.TabularInline):
    model = WorkflowStage
    extra = 0


@admin.register(WorkflowDefinition)
class DefAdmin(admin.ModelAdmin):
    inlines = [StageInline]
    list_display = ("name", "doc_type", "version", "is_active")


admin.site.register([RoutingRule, WorkflowInstance, WorkflowTask, WorkflowAction])
