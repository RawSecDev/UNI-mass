from django.db import models

from apps.core.models import TimeStampedModel, TenantModel


class VerificationStatus(models.TextChoices):
    DRAFT = "DRAFT", "Draft"
    CLAIMED = "CLAIMED", "Claimed"
    VERIFIED = "VERIFIED", "Verified"
    REJECTED = "REJECTED", "Rejected"


class VerifiedActivity(TenantModel):
    """Base for ORIC activities: only VERIFIED rows feed SAR/KPIs."""
    status = models.CharField(
        max_length=10, choices=VerificationStatus.choices, default=VerificationStatus.DRAFT
    )
    rejection_reason = models.TextField(blank=True)

    class Meta:
        abstract = True


class Publication(VerifiedActivity):
    employee = models.ForeignKey("people.Employee", on_delete=models.CASCADE, related_name="publications")
    title = models.CharField(max_length=400)
    journal = models.CharField(max_length=300, blank=True)
    doi = models.CharField(max_length=200, blank=True, db_index=True)
    year = models.PositiveIntegerField()
    impact_factor = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    hec_recognized = models.BooleanField(default=False)
    author_position = models.CharField(max_length=20, blank=True)  # first/second/corresponding/co
    claimed_in_a2 = models.BooleanField(default=False)  # blocks double-claim in D

    def __str__(self):
        return self.title[:80]


class PublicationAuthor(models.Model):
    publication = models.ForeignKey(Publication, on_delete=models.CASCADE, related_name="authors")
    name = models.CharField(max_length=200)
    position = models.PositiveIntegerField()
    is_corresponding = models.BooleanField(default=False)


class ResearchGrant(VerifiedActivity):
    employee = models.ForeignKey("people.Employee", on_delete=models.CASCADE, related_name="grants")
    title = models.CharField(max_length=300)
    funding_agency = models.CharField(max_length=200, blank=True)
    amount_million = models.DecimalField(max_digits=10, decimal_places=3, default=0)
    role = models.CharField(max_length=10, default="PI")  # PI | CO_PI
    status_year = models.CharField(max_length=12, default="EARNED")  # earned/ongoing/completed
    year = models.PositiveIntegerField()
    has_rd_component = models.BooleanField(default=True)


class Project(VerifiedActivity):
    """Competitive research/development project submission."""
    employee = models.ForeignKey("people.Employee", on_delete=models.CASCADE, related_name="projects")
    title = models.CharField(max_length=300)
    funding_agency = models.CharField(max_length=200, blank=True)
    oric_screened = models.BooleanField(default=False)
    submitted_to_funder = models.BooleanField(default=False)
    year = models.PositiveIntegerField()


class Patent(VerifiedActivity):
    employee = models.ForeignKey("people.Employee", on_delete=models.CASCADE, related_name="patents")
    title = models.CharField(max_length=300)
    kind = models.CharField(max_length=60, blank=True)  # patent/variety/breed/tech/product/trademark/genome
    certified = models.BooleanField(default=False)  # certified vs submitted
    is_main_filer = models.BooleanField(default=True)
    year = models.PositiveIntegerField()


class Startup(VerifiedActivity):
    employee = models.ForeignKey("people.Employee", on_delete=models.CASCADE, related_name="startups")
    name = models.CharField(max_length=200)
    incubator = models.CharField(max_length=20, default="BIC")  # BIC/NIC
    role = models.CharField(max_length=20, default="FOUNDER")  # FOUNDER/CO_FOUNDER/SUPERVISOR
    turnover_million = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    year = models.PositiveIntegerField()


class Award(VerifiedActivity):
    employee = models.ForeignKey("people.Employee", on_delete=models.CASCADE, related_name="awards")
    title = models.CharField(max_length=300)
    level = models.CharField(max_length=15, default="NATIONAL")  # INTERNATIONAL/NATIONAL
    body = models.CharField(max_length=200, blank=True)
    year = models.PositiveIntegerField()


class Supervision(VerifiedActivity):
    employee = models.ForeignKey("people.Employee", on_delete=models.CASCADE, related_name="supervisions")
    student_name = models.CharField(max_length=200)
    level = models.CharField(max_length=10)  # PHD / MS / FYP / SEMINAR
    role = models.CharField(max_length=15)   # SUPERVISOR / CO_SUPERVISOR / MEMBER
    produced = models.BooleanField(default=True)  # produced vs ongoing
    student_published_article = models.BooleanField(default=False)
    year = models.PositiveIntegerField()


class OutreachActivity(VerifiedActivity):
    employee = models.ForeignKey("people.Employee", on_delete=models.CASCADE, related_name="outreach")
    kind = models.CharField(max_length=60)
    title = models.CharField(max_length=300)
    international = models.BooleanField(default=False)
    role = models.CharField(max_length=40, blank=True)  # organizer/member/speaker...
    days = models.PositiveSmallIntegerField(default=1)
    foreign_speakers = models.PositiveSmallIntegerField(default=0)
    national_speakers = models.PositiveSmallIntegerField(default=0)
    date = models.DateField(null=True, blank=True)


class ConsultancyAgreement(VerifiedActivity):
    employee = models.ForeignKey("people.Employee", on_delete=models.CASCADE, related_name="consultancies")
    title = models.CharField(max_length=300)
    party = models.CharField(max_length=200, blank=True)
    amount_million = models.DecimalField(max_digits=10, decimal_places=3, default=0)
    year = models.PositiveIntegerField()


class Technology(VerifiedActivity):
    employee = models.ForeignKey("people.Employee", on_delete=models.CASCADE, related_name="technologies")
    title = models.CharField(max_length=300)
    kind = models.CharField(max_length=60, blank=True)  # ncbi_strain/policy_brief/tech...
    year = models.PositiveIntegerField()


class IndustryLinkage(VerifiedActivity):
    employee = models.ForeignKey("people.Employee", on_delete=models.CASCADE, related_name="linkages")
    party = models.CharField(max_length=200)
    kind = models.CharField(max_length=10, default="MOU")  # MOU/LOI
    international = models.BooleanField(default=False)
    year = models.PositiveIntegerField()


class InventionDisclosure(VerifiedActivity):
    employee = models.ForeignKey("people.Employee", on_delete=models.CASCADE, related_name="disclosures")
    title = models.CharField(max_length=300)
    year = models.PositiveIntegerField()


class VerificationRequest(TenantModel):
    category = models.CharField(max_length=60)
    record_id = models.CharField(max_length=64)
    office = models.CharField(max_length=60)   # from VerificationOfficeMap
    decided = models.BooleanField(default=False)
    approved = models.BooleanField(null=True)
    reason = models.TextField(blank=True)


class VerificationOfficeMap(TenantModel):
    category = models.CharField(max_length=60)
    office = models.CharField(max_length=60)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tenant", "category"], name="uniq_officemap_per_tenant")
        ]


class Announcement(TenantModel):
    title = models.CharField(max_length=300)
    body = models.TextField(blank=True)
    audience = models.CharField(max_length=30, default="ALL")
    publish_at = models.DateTimeField(null=True, blank=True)


class FundingOpportunity(TenantModel):
    title = models.CharField(max_length=300)
    agency = models.CharField(max_length=200, blank=True)
    deadline = models.DateField(null=True, blank=True)
    url = models.URLField(blank=True)
