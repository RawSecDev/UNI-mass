from django.contrib import admin

from .models import (
    AdminAssignment, AuthorityAssignment, Campus, Delegation, Faculty, OrgUnit, Post,
)

admin.site.register([Campus, Faculty, OrgUnit, Post, AuthorityAssignment, AdminAssignment, Delegation])
