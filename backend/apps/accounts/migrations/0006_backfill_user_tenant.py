"""Existing users predate tenancy: attach them to the default tenant so the
middleware scopes them back into their university. Superusers and the
platform owner stay tenant-less by design."""
from django.db import migrations


def backfill(apps, schema_editor):
    Tenant = apps.get_model("core", "Tenant")
    User = apps.get_model("accounts", "User")
    tenant = Tenant.objects.filter(code="demo-uni").first()
    if not tenant:
        return
    User.objects.filter(tenant__isnull=True, is_superuser=False).exclude(
        username="owner").update(tenant=tenant)


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0005_alter_user_p_no"),
        ("core", "0002_tenant"),
        ("sar", "0005_backfill_default_tenant"),
    ]
    operations = [migrations.RunPython(backfill, migrations.RunPython.noop)]
