"""Backfill: all pre-SaaS data belongs to tenant #1 — the demo university.

Every existing row across every app gets tenant=the default tenant. New tenants
are provisioned empty afterwards (see Part VI of multi-reports.md).
"""

from django.db import migrations


def backfill(apps, schema_editor):
    Tenant = apps.get_model("core", "Tenant")
    tenant, _ = Tenant.objects.get_or_create(
        code="demo-uni",
        defaults={
            "name": "Demo University",
            "status": "ACTIVE",
            "plan": "enterprise",
            "contact_email": "admin@demo.edu",
        },
    )

    # (app_label, model_name) for every model that gained a tenant FK.
    scoped = [
        ("accounts", "User"), ("accounts", "UserRole"), ("accounts", "AccountClaimRequest"),
        ("accounts", "OTPChallenge"), ("accounts", "AttendanceRecord"),
        ("audit", "AuditEntry"),
        ("evidence", "EvidenceFile"), ("evidence", "EvidenceVersion"), ("evidence", "EvidenceLink"),
        ("forms", "FormTemplate"), ("forms", "FormSection"), ("forms", "FormParameter"),
        ("notifications", "Notification"), ("notifications", "NotificationPreference"),
        ("notifications", "EmailTemplate"),
        ("org", "Campus"), ("org", "Faculty"), ("org", "OrgUnit"), ("org", "Post"),
        ("org", "AuthorityAssignment"), ("org", "AdminAssignment"), ("org", "Delegation"),
        ("oric", "Publication"), ("oric", "ResearchGrant"), ("oric", "Project"), ("oric", "Patent"),
        ("oric", "Startup"), ("oric", "Award"), ("oric", "Supervision"), ("oric", "OutreachActivity"),
        ("oric", "ConsultancyAgreement"), ("oric", "Technology"), ("oric", "IndustryLinkage"),
        ("oric", "InventionDisclosure"), ("oric", "VerificationRequest"),
        ("oric", "VerificationOfficeMap"), ("oric", "Announcement"), ("oric", "FundingOpportunity"),
        ("people", "Employee"), ("people", "Qualification"), ("people", "Experience"),
        ("people", "DesignationHistory"), ("people", "Training"), ("people", "ProfileChangeRequest"),
        ("sar", "EvaluationCycle"), ("sar", "CycleDeadline"), ("sar", "GradeBand"),
        ("sar", "IncrementRule"), ("sar", "SAR"), ("sar", "SARValue"), ("sar", "PenPicture"),
        ("sar", "SARSnapshot"), ("sar", "ReopenRequest"), ("sar", "SARPerformanceYear"),
        ("sar", "SARGrievance"),
        ("workflow", "WorkflowDefinition"), ("workflow", "WorkflowStage"), ("workflow", "RoutingRule"),
        ("workflow", "WorkflowInstance"), ("workflow", "WorkflowTask"), ("workflow", "WorkflowAction"),
        ("workspace", "CalendarEvent"),
    ]
    for app_label, model_name in scoped:
        try:
            model = apps.get_model(app_label, model_name)
        except LookupError:
            continue
        model.objects.filter(tenant__isnull=True).update(tenant=tenant)


def noop(apps, schema_editor):
    pass  # tenant ownership is not reversible — rows keep their tenant on rollback


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0002_tenant"),
        ("accounts", "0004_accountclaimrequest_tenant_attendancerecord_tenant_and_more"),
        ("audit", "0003_auditentry_tenant"),
        ("evidence", "0003_evidencefile_tenant_evidencelink_tenant_and_more"),
        ("forms", "0004_formparameter_tenant_formsection_tenant_and_more"),
        ("notifications", "0002_emailtemplate_tenant_notification_tenant_and_more"),
        ("org", "0003_adminassignment_tenant_authorityassignment_tenant_and_more"),
        ("oric", "0003_announcement_tenant_award_tenant_and_more"),
        ("people", "0002_designationhistory_tenant_employee_tenant_and_more"),
        ("workflow", "0004_routingrule_tenant_workflowaction_tenant_and_more"),
        ("workspace", "0002_calendarevent_tenant"),
        ("sar", "0004_cycledeadline_tenant_evaluationcycle_tenant_and_more"),
    ]

    operations = [
        migrations.RunPython(backfill, noop),
    ]
