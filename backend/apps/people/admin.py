from django.contrib import admin

from .models import (
    DesignationHistory, Employee, Experience, ProfileChangeRequest,
    Qualification, Training,
)


class Children(admin.StackedInline):
    extra = 0


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("p_no", "full_name", "designation", "org_unit", "is_active")
    search_fields = ("p_no", "full_name", "cnic")
    list_filter = ("designation", "appointment_type", "is_active")


admin.site.register([Qualification, Experience, DesignationHistory, Training, ProfileChangeRequest])
