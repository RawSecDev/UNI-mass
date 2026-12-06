from django.db import models

from apps.core.models import TimeStampedModel, TenantModel, TenantManager


class VerificationStatus(models.TextChoices):
    DRAFT = "DRAFT", "Draft"
    CLAIMED = "CLAIMED", "Claimed"
    QUERIED = "QUERIED", "Queried"
    VERIFIED = "VERIFIED", "Verified"
    REJECTED = "REJECTED", "Rejected"
    SUPERSEDED = "SUPERSEDED", "Superseded"


class VerifiedActivity(TenantModel):
    """Base for ORIC activities: only VERIFIED rows feed SAR/KPIs."""
    status = models.CharField(
        max_length=10, choices=VerificationStatus.choices, default=VerificationStatus.DRAFT
    )
    rejection_reason = models.TextField(blank=True)
    # Domain 12 — evidence & provenance as first-class infrastructure
    evidence_url = models.URLField(blank=True)
    verified_by = models.ForeignKey(
        "accounts.User", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="+",
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    verifying_office = models.CharField(max_length=40, blank=True)  # ORIC / HOD / DEAN — routing
    verification_note = models.TextField(blank=True)
    reporting_period = models.ForeignKey(
        "core.ReportingPeriod", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="%(class)s_rows",
        help_text="Canonical reporting window; integer year remains as legacy/backfill input.",
    )
    # Canonical datapool envelope: provenance, real dates, versions and verification hash.
    source = models.CharField(max_length=20, default="SELF", db_index=True)  # SELF/ORCID/CROSSREF/OPENALEX/IMPORT/HR/SYSTEM
    source_ref = models.CharField(max_length=160, blank=True)
    period_start = models.DateField(null=True, blank=True)
    period_end = models.DateField(null=True, blank=True)
    version = models.PositiveIntegerField(default=1)
    supersedes = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    superseded_by = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    verified_payload_hash = models.CharField(max_length=64, blank=True)

    class Meta:
        abstract = True

    SYSTEM_FIELDS = {
        "id", "created_at", "updated_at", "status", "rejection_reason", "verified_by",
        "verified_at", "verifying_office", "verification_note", "reporting_period",
        "version", "supersedes", "superseded_by", "verified_payload_hash",
    }

    def payload_dict(self):
        """Business payload used for immutability hashes and amendment copies."""
        data = {}
        for field in self._meta.fields:
            if field.name in self.SYSTEM_FIELDS or getattr(field, "auto_created", False):
                continue
            if field.name == "tenant":
                data[field.name] = str(getattr(self, "tenant_id", "") or "")
            elif field.is_relation:
                data[field.name] = str(getattr(self, field.attname, "") or "")
            else:
                data[field.name] = getattr(self, field.name, None)
        return data

    def payload_hash(self):
        import hashlib, json
        raw = json.dumps(self.payload_dict(), sort_keys=True, default=str)
        return hashlib.sha256(raw.encode()).hexdigest()

    def business_payload_changed(self, other):
        return self.payload_hash() != other.payload_hash()

    def seal_verification(self, user, office):
        from django.utils import timezone
        self.status = VerificationStatus.VERIFIED
        self.rejection_reason = ""
        self.verified_by = user
        self.verified_at = timezone.now()
        self.verifying_office = office
        self.verified_payload_hash = self.payload_hash()

    def amendment(self):
        """Return an unsaved next-version draft which supersedes this verified row."""
        if self.status != VerificationStatus.VERIFIED:
            raise ValueError("Only verified records can be amended.")
        payload = self.payload_dict()
        copy = type(self)()
        for field in self._meta.fields:
            if field.name in self.SYSTEM_FIELDS or getattr(field, "auto_created", False):
                continue
            if field.is_relation:
                setattr(copy, field.attname, getattr(self, field.attname))
            else:
                setattr(copy, field.name, getattr(self, field.name))
        copy.status = VerificationStatus.DRAFT
        copy.version = (self.version or 1) + 1
        copy.supersedes = self
        copy.verified_payload_hash = ""
        copy.source_ref = self.source_ref
        return copy

    def _enforce_verified_immutability(self):
        if not self.pk or self.status != VerificationStatus.VERIFIED:
            return
        previous = type(self).all_objects.filter(pk=self.pk).first()
        if previous and previous.status == VerificationStatus.VERIFIED and previous.verified_payload_hash and self.business_payload_changed(previous):
            from django.core.exceptions import ValidationError
            raise ValidationError("Verified records are immutable; create an amendment instead.")

    def _assign_default_reporting_period(self):
        tenant_id = self.tenant_id
        if tenant_id is None:
            from apps.core.tenancy import get_current_tenant
            current = get_current_tenant()
            tenant_id = current.id if current is not None else None
        if self.reporting_period_id or not getattr(self, "year", None) or not tenant_id:
            return
        from apps.core.models import ReportingPeriod
        self.reporting_period = ReportingPeriod.all_objects.filter(
            tenant_id=tenant_id, kind="CALENDAR_YEAR", start_date__year=self.year).first()

    def _assign_period_dates(self):
        import datetime
        year = getattr(self, "year", None)
        if self.period_start is None and year:
            self.period_start = datetime.date(int(year), 1, 1)
        if self.period_end is None and year:
            self.period_end = datetime.date(int(year), 12, 31)

    def save(self, *args, **kwargs):
        self._enforce_verified_immutability()
        self._assign_period_dates()
        self._assign_default_reporting_period()
        super().save(*args, **kwargs)


def canonical_identity(*parts):
    import hashlib
    return hashlib.sha256("|".join((str(p or "").strip().lower()) for p in parts).encode()).hexdigest()


class CanonicalWork(TenantModel):
    """Canonical identity for a research output/award independent of how many
    faculty members claim it. Per-employee rows become claims against this object."""
    class Kind(models.TextChoices):
        PUBLICATION = "PUBLICATION", "Publication"
        GRANT = "GRANT", "Grant"

    kind = models.CharField(max_length=15, choices=Kind.choices)
    title = models.CharField(max_length=500)
    year = models.PositiveIntegerField(null=True, blank=True)
    doi = models.CharField(max_length=200, blank=True, db_index=True)
    grant_number = models.CharField(max_length=80, blank=True, db_index=True)
    identity_hash = models.CharField(max_length=64, db_index=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tenant", "kind", "identity_hash"], name="uniq_canonical_work_identity")
        ]

    @staticmethod
    def publication_hash(title, doi, year):
        return canonical_identity("doi", doi) if doi else canonical_identity("title", title, year)

    @staticmethod
    def grant_hash(title, grant_number, year):
        return canonical_identity("grant", grant_number) if grant_number else canonical_identity("title", title, year)

    def __str__(self):
        return self.title[:100]


class WorkClaim(TenantModel):
    """A faculty member's claim/authorship/participation in a CanonicalWork."""
    work = models.ForeignKey(CanonicalWork, on_delete=models.CASCADE, related_name="claims")
    employee = models.ForeignKey("people.Employee", on_delete=models.CASCADE, related_name="work_claims")
    publication = models.ForeignKey("oric.Publication", null=True, blank=True, on_delete=models.SET_NULL, related_name="canonical_claims")
    grant = models.ForeignKey("oric.ResearchGrant", null=True, blank=True, on_delete=models.SET_NULL, related_name="canonical_claims")
    role = models.CharField(max_length=30, blank=True)
    position = models.PositiveIntegerField(null=True, blank=True)
    is_corresponding = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["work", "employee"], name="uniq_work_claim_per_employee")
        ]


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
    # Domain 6 — publication typing for multi-report reuse
    pub_type = models.CharField(max_length=20, default="JOURNAL_IF", db_index=True)
    # JOURNAL_IF / JOURNAL_NON_IF / CONFERENCE / POPULAR / ABSTRACT / BOOK / BOOK_CHAPTER
    issn = models.CharField(max_length=20, blank=True)
    isbn = models.CharField(max_length=20, blank=True)  # books/chapters
    volume = models.CharField(max_length=20, blank=True)
    issue = models.CharField(max_length=20, blank=True)
    pages = models.CharField(max_length=30, blank=True)
    publisher = models.CharField(max_length=200, blank=True)
    month = models.PositiveSmallIntegerField(null=True, blank=True)
    hec_category = models.CharField(max_length=2, blank=True)  # W / X / Y
    quartile = models.CharField(max_length=3, blank=True)  # Q1..Q4
    indexing = models.CharField(max_length=80, blank=True)  # WoS / Scopus / ...
    foreign_publisher = models.BooleanField(default=False)  # proforma foreign/local mandate

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        ih = CanonicalWork.publication_hash(self.title, self.doi, self.year)
        work, _ = CanonicalWork.objects.get_or_create(
            tenant=self.tenant, kind=CanonicalWork.Kind.PUBLICATION, identity_hash=ih,
            defaults={"title": self.title, "year": self.year, "doi": self.doi})
        claim, _ = WorkClaim.objects.get_or_create(
            tenant=self.tenant, work=work, employee=self.employee,
            defaults={"publication": self, "role": self.author_position or ""})
        if claim.publication_id is None:
            claim.publication = self
            claim.save(update_fields=["publication"])

    def __str__(self):
        return self.title[:80]


class PublicationAuthor(models.Model):
    tenant = models.ForeignKey("core.Tenant", null=True, blank=True, on_delete=models.CASCADE, related_name="publicationauthors")
    objects = TenantManager()
    all_objects = models.Manager()

    publication = models.ForeignKey(Publication, on_delete=models.CASCADE, related_name="authors")
    name = models.CharField(max_length=200)
    position = models.PositiveIntegerField()
    is_corresponding = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        if self.tenant_id is None:
            if self.publication_id and self.publication.tenant_id:
                self.tenant = self.publication.tenant
            else:
                from apps.core.tenancy import get_current_tenant
                current = get_current_tenant()
                if current is not None:
                    self.tenant = current
        super().save(*args, **kwargs)


class ResearchGrant(VerifiedActivity):
    employee = models.ForeignKey("people.Employee", on_delete=models.CASCADE, related_name="grants")
    title = models.CharField(max_length=300)
    funding_agency = models.CharField(max_length=200, blank=True)
    amount_million = models.DecimalField(max_digits=10, decimal_places=3, default=0)
    role = models.CharField(max_length=10, default="PI")  # PI | CO_PI
    status_year = models.CharField(max_length=12, default="EARNED")  # earned/ongoing/completed
    year = models.PositiveIntegerField()
    has_rd_component = models.BooleanField(default=True)
    # Domain 7 — grant identity enables cross-claim duplicate detection
    grant_number = models.CharField(max_length=80, blank=True, db_index=True)
    oric_file_ref = models.CharField(max_length=80, blank=True)
    funding_program = models.CharField(max_length=150, blank=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    co_investigators = models.CharField(max_length=400, blank=True)


    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        ih = CanonicalWork.grant_hash(self.title, self.grant_number, self.year)
        work, _ = CanonicalWork.objects.get_or_create(
            tenant=self.tenant, kind=CanonicalWork.Kind.GRANT, identity_hash=ih,
            defaults={"title": self.title, "year": self.year, "grant_number": self.grant_number})
        claim, _ = WorkClaim.objects.get_or_create(
            tenant=self.tenant, work=work, employee=self.employee,
            defaults={"grant": self, "role": self.role or ""})
        if claim.grant_id is None:
            claim.grant = self
            claim.save(update_fields=["grant"])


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
    # Domain 8 — registration identity
    application_number = models.CharField(max_length=80, blank=True)
    filing_date = models.DateField(null=True, blank=True)
    grant_date = models.DateField(null=True, blank=True)
    certifying_body = models.CharField(max_length=150, blank=True)
    country = models.CharField(max_length=80, blank=True)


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
    student_article = models.ForeignKey(
        Publication, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="supervision_claims",
        help_text="ISSN article underpinning the 2.5-weight MS supervision claim",
    )
    year = models.PositiveIntegerField()
    # Domain 5 — the proforma gates live here
    student_reg_no = models.CharField(max_length=40, blank=True)
    thesis_title = models.CharField(max_length=400, blank=True)
    degree_program = models.CharField(max_length=120, blank=True)
    admission_date = models.DateField(null=True, blank=True)
    comprehensive_date = models.DateField(null=True, blank=True)  # comprehensive-exam gate
    defense_date = models.DateField(null=True, blank=True)
    stage = models.CharField(max_length=15, default="SYNOPSIS")
    # SYNOPSIS / COMPREHENSIVE / WRITING / DEFENSE / COMPLETED
    committee = models.CharField(max_length=400, blank=True)


class OutreachActivity(VerifiedActivity):
    employee = models.ForeignKey("people.Employee", on_delete=models.CASCADE, related_name="outreach")
    kind = models.CharField(max_length=60)
    title = models.CharField(max_length=300)
    international = models.BooleanField(default=False)
    national = models.BooleanField(default=False)  # derived: ≥3 outside-university national speakers
    role = models.CharField(max_length=40, blank=True)  # organizer/member/speaker...
    days = models.PositiveSmallIntegerField(default=1)
    foreign_speakers = models.PositiveSmallIntegerField(default=0)
    national_speakers = models.PositiveSmallIntegerField(default=0)
    date = models.DateField(null=True, blank=True)
    # Domain 9 — "approved by the university" is the proforma mandate
    end_date = models.DateField(null=True, blank=True)
    venue = models.CharField(max_length=200, blank=True)
    organizing_body = models.CharField(max_length=200, blank=True)
    approval_ref = models.CharField(max_length=100, blank=True)  # notification/letter number
    approval_authority = models.CharField(max_length=150, blank=True)

    EVENT_KINDS = {"event", "conference", "workshop", "symposium", "seminar"}

    def derive_scope(self):
        """Proforma derivation: international is never a self-declared flag for
        events — 3 foreign speakers for ≥2-day events, 2 for 1-day events.
        National means at least 3 speakers from outside the university."""
        if (self.kind or "").strip().lower() not in self.EVENT_KINDS:
            return
        threshold = 3 if (self.days or 1) >= 2 else 2
        self.international = (self.foreign_speakers or 0) >= threshold
        self.national = not self.international and (self.national_speakers or 0) >= 3

    def save(self, *args, **kwargs):
        self.derive_scope()
        super().save(*args, **kwargs)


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
    ncbi_accession = models.CharField(max_length=60, blank=True)  # one-click external verification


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


class TeachingAssignment(VerifiedActivity):
    """Domain 4 — one row per course per semester. Biggest pool payload:
    SAR A1 credit-hours, HES teaching load, QEC/PEC course files all consume this.
    Verification routes to HoD, not ORIC."""
    employee = models.ForeignKey("people.Employee", on_delete=models.CASCADE, related_name="teaching")
    course_code = models.CharField(max_length=30)
    course_title = models.CharField(max_length=300)
    course = models.ForeignKey("org.Course", null=True, blank=True, on_delete=models.SET_NULL, related_name="teaching_assignments")
    academic_program = models.ForeignKey("org.AcademicProgram", null=True, blank=True, on_delete=models.SET_NULL, related_name="teaching_assignments")
    program = models.CharField(max_length=120, blank=True)  # e.g. BS Computer Science
    level = models.CharField(max_length=10, default="BS")  # BS / MS / PHD
    section = models.CharField(max_length=20, blank=True)
    term = models.CharField(max_length=10, default="FALL")  # SPRING / FALL / SUMMER
    year = models.PositiveIntegerField()
    credit_hours = models.DecimalField(max_digits=4, decimal_places=1, default=3)
    weekly_contact_hours = models.DecimalField(max_digits=4, decimal_places=1, default=3)
    practical_hours = models.DecimalField(max_digits=4, decimal_places=1, default=0)
    joint_teacher = models.CharField(max_length=200, blank=True)  # 1.5-credit practical rule
    enrollment = models.PositiveIntegerField(null=True, blank=True)
    lms_link = models.URLField(blank=True)
    feedback_score = models.DecimalField(max_digits=3, decimal_places=1, null=True, blank=True)  # QEC input


class CourseFile(VerifiedActivity):
    """QEC/PEC course-file evidence pack — one per taught course offering."""
    employee = models.ForeignKey("people.Employee", on_delete=models.CASCADE, related_name="course_files")
    teaching_assignment = models.ForeignKey(
        TeachingAssignment, null=True, blank=True, on_delete=models.SET_NULL, related_name="course_files")
    program = models.CharField(max_length=150, blank=True)
    term = models.CharField(max_length=10, blank=True)
    year = models.PositiveIntegerField()
    description = models.TextField(blank=True)  # contents, textbooks, weekly breakdown, office hours
    assessment_tools = models.TextField(blank=True)  # tools + weightages
    grading_policy = models.TextField(blank=True)
    exam_schedule = models.TextField(blank=True)  # sessional/midterm/final schedule
    question_papers_url = models.URLField(blank=True)
    model_solutions_url = models.URLField(blank=True)
    best_answers_url = models.URLField(blank=True)
    worst_answers_url = models.URLField(blank=True)
    average_answers_url = models.URLField(blank=True)
    makeup_classes = models.TextField(blank=True)
    lab_breakdown = models.TextField(blank=True)
    corrective_actions = models.TextField(blank=True)  # CQI notes
    feedback_score = models.DecimalField(max_digits=3, decimal_places=1, null=True, blank=True)
    feedback_responses = models.PositiveIntegerField(null=True, blank=True)

    def completeness(self):
        required = [
            self.description, self.assessment_tools, self.grading_policy,
            self.exam_schedule, self.question_papers_url, self.model_solutions_url,
            self.best_answers_url, self.worst_answers_url, self.average_answers_url,
            self.corrective_actions,
        ]
        present = sum(bool(x) for x in required)
        if self.feedback_score is not None:
            present += 1
        return round(present / (len(required) + 1) * 100)


class CourseCLO(VerifiedActivity):
    """CLO → PLO mapping and measured attainment for QEC/PEC course files."""
    employee = models.ForeignKey("people.Employee", on_delete=models.CASCADE, related_name="course_clos")
    course_file = models.ForeignKey(CourseFile, null=True, blank=True, on_delete=models.CASCADE, related_name="clos")
    teaching_assignment = models.ForeignKey(
        TeachingAssignment, null=True, blank=True, on_delete=models.SET_NULL, related_name="clos")
    code = models.CharField(max_length=20)  # CLO1, CLO2...
    description = models.CharField(max_length=300, blank=True)
    taxonomy_level = models.CharField(max_length=30, blank=True)  # Bloom level
    plo_code = models.CharField(max_length=30)  # mapped PLO
    plo = models.ForeignKey("org.ProgramLearningOutcome", null=True, blank=True, on_delete=models.SET_NULL, related_name="clo_mappings")
    weight_percent = models.DecimalField(max_digits=5, decimal_places=1, default=0)
    attainment_percent = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    year = models.PositiveIntegerField()


class ProfessionalService(VerifiedActivity):
    """Domain 10 — absent from SAR but in every CV/tenure dossier:
    editorships, reviewing, external examining, society memberships."""
    employee = models.ForeignKey("people.Employee", on_delete=models.CASCADE, related_name="prof_service")
    kind = models.CharField(max_length=20, default="REVIEWING")
    # EDITORSHIP / REVIEWING / THESIS_EXAMINING / CONFERENCE_ORG / SOCIETY
    title = models.CharField(max_length=300)  # journal/society/event name
    detail = models.CharField(max_length=300, blank=True)  # role, membership no, etc.
    year = models.PositiveIntegerField()


class FacultyDevelopment(VerifiedActivity):
    """Domain 11 — trainings/workshops/certifications attended.
    Promotion dossiers and CVs consume this."""
    employee = models.ForeignKey("people.Employee", on_delete=models.CASCADE, related_name="faculty_dev")
    title = models.CharField(max_length=300)
    organizer = models.CharField(max_length=200, blank=True)
    days = models.PositiveSmallIntegerField(default=1)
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
