from rest_framework.routers import DefaultRouter

from . import models as m
from .views import ActivityViewSet

REGISTERS = {
    "publications": m.Publication,
    "grants": m.ResearchGrant,
    "projects": m.Project,
    "patents": m.Patent,
    "startups": m.Startup,
    "awards": m.Award,
    "supervisions": m.Supervision,
    "outreach": m.OutreachActivity,
    "consultancies": m.ConsultancyAgreement,
    "technologies": m.Technology,
    "linkages": m.IndustryLinkage,
    "disclosures": m.InventionDisclosure,
    "teaching": m.TeachingAssignment,
    "coursefiles": m.CourseFile,
    "courseclos": m.CourseCLO,
    "profservice": m.ProfessionalService,
    "facdev": m.FacultyDevelopment,
}

router = DefaultRouter()
for prefix, model in REGISTERS.items():
    router.register(
        prefix,
        type(f"{model.__name__}ViewSet", (ActivityViewSet,), {"model": model}),
        basename=f"oric-{prefix}",
    )

urlpatterns = router.urls
