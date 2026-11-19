from django.contrib import admin

from .models import (
    Announcement, Award, ConsultancyAgreement, FundingOpportunity,
    IndustryLinkage, InventionDisclosure, OutreachActivity, Patent, Project,
    Publication, ResearchGrant, Startup, Supervision, Technology,
    VerificationOfficeMap, VerificationRequest,
)

admin.site.register([
    Publication, ResearchGrant, Project, Patent, Startup, Award, Supervision,
    OutreachActivity, ConsultancyAgreement, Technology, IndustryLinkage,
    InventionDisclosure, VerificationRequest, VerificationOfficeMap,
    Announcement, FundingOpportunity,
])
