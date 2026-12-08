"""Generated reports beyond SAR — HEC HES Faculty Detail and faculty CVs.

The datapool is the source of truth; these are projections, not parallel registers.
"""
from io import BytesIO, StringIO
from html import escape

from django.db.models import Sum
from django.http import HttpResponse
from django.template.loader import render_to_string

HES_HEADERS = [
    "UNIVERSITY_ID", "UNIVERSITY_NAME", "CAMPUS_TYPE", "CAMPUS_CITY", "DEPARTMENT_NAME",
    "UNIVERSITY_DEPARTMENT_ID", "Academic faculty", "Name of Faculty Member ", "Gender",
    "CNIC No. (e.g. 6110183431269)", "Passport No. (only for Foreign Faculty Members)",
    "Official Email", "Primary Cell No. (0000-0000000)", "Nationality (Country Name)",
    "Current Actual Designation (As per Appointment/ Promotion)",
    'Current Actual Designation (in case value of Column "O" is "Any Other")',
    "Additional Charge (if any i.e. HOD, CoE, Director QEC etc.)",
    "Highest Degree Level (only Completed) ", "Highest Degree Name (only Completed)",
    "Year of Completion of Highest Degree", "Subject of  Specialization of Highest Degree",
    "Highest Degree Awarding Institute", "Faculty Type \n(Full Time/Part Time)",
    "Scale Type BPS/ TTS etc.  (Only for Public Sector Universities)", "Date of Birth",
    "Date of Joining", "Relieving/Retirement Date (Only for Relieved Retired Faculty Members)",
    "Working Status During FY 2023-24", "Working Status During FY 2024-25", "System Comments",
    "University Comments", "HEC Comments", "Field Count", "Age at the time of Joining",
]

_DEGREE_ORDER = {"POSTDOC": 6, "PHD": 5, "MPHIL": 4, "MS": 4, "MA": 3, "MSC": 3, "BS": 2, "BA": 2, "BSC": 2}


def _degree_type(q):
    raw = (q.degree_type or q.degree or "").upper().replace(".", "").replace(" ", "")
    for key, rank in sorted(_DEGREE_ORDER.items(), key=lambda x: -x[1]):
        if key in raw:
            return key
    return (q.degree_type or q.degree or "").upper()


def _highest_qualification(employee):
    quals = list(employee.qualifications.all())
    if not quals:
        return None
    return max(quals, key=lambda q: (_DEGREE_ORDER.get(_degree_type(q), 1), q.year or 0))


def _current_additional_charge(employee):
    if not employee.user_id:
        return ""
    from apps.org.models import AuthorityAssignment
    a = AuthorityAssignment.objects.filter(
        user_id=employee.user_id, end_date__isnull=True).select_related("post").first()
    return a.post.title if a and a.post else ""


def _hes_row(tenant, emp):
    hq = _highest_qualification(emp)
    designation = emp.get_designation_display() if hasattr(emp, "get_designation_display") else emp.designation
    scale = "TTS" if emp.appointment_type == "TTS" else f"BPS-{emp.bps_grade}" if emp.bps_grade else "BPS"
    working = "Working" if emp.is_active else "Relieved/Retired"
    return [
        tenant.code, tenant.name, "Main Campus", "", getattr(emp.org_unit, "name", ""),
        str(emp.org_unit_id or ""), getattr(emp.faculty, "name", ""), emp.full_name,
        emp.gender.title(), (emp.cnic or "").replace("-", ""), "", emp.official_email, emp.cell,
        emp.nationality or "Pakistani", designation, "", _current_additional_charge(emp),
        _degree_type(hq) if hq else "", hq.degree if hq else "", hq.year if hq else "",
        hq.field if hq else "", hq.institute if hq else "", "Full Time", scale,
        emp.date_of_birth, emp.date_of_joining, emp.retirement_or_contract_expiry,
        working, working, "", "", "", "", "",
    ]


def hes_employee_queryset(tenant):
    from apps.people.models import ACADEMIC_DESIGNATIONS, Employee
    return Employee.all_objects.filter(
        tenant=tenant, is_active=True, designation__in=ACADEMIC_DESIGNATIONS,
    ).select_related("org_unit", "faculty", "user").prefetch_related("qualifications").order_by("p_no")


def hes_faculty_rows(tenant):
    """Rows exactly under the HEC Faculty Detail 2023-24/2024-25 header order."""
    for emp in hes_employee_queryset(tenant):
        yield _hes_row(tenant, emp)


def _hes_validation(emp, row, hq):
    """Human-readable validation findings for the HEC HES row."""
    problems = []
    def req(index, label):
        if row[index] in (None, ""):
            problems.append(f"missing {label}")
    req(4, "department") ; req(7, "name") ; req(8, "gender") ; req(9, "CNIC")
    req(11, "official email") ; req(12, "cell") ; req(14, "designation")
    req(17, "highest degree level") ; req(18, "highest degree name")
    req(19, "degree completion year") ; req(21, "degree awarding institute")
    req(24, "date of birth") ; req(25, "date of joining")
    cnic = str(row[9] or "")
    if cnic and (not cnic.isdigit() or len(cnic) != 13):
        problems.append("CNIC must be 13 digits without dashes")
    if hq and not hq.hec_attestation_ref:
        problems.append("HEC attestation/equivalency reference missing")
    if emp.date_of_birth and emp.date_of_joining and emp.date_of_joining < emp.date_of_birth:
        problems.append("joining date before date of birth")
    return "; ".join(problems) or "OK"


def hes_xlsx_response(tenant):
    rows, validation = [], []
    for emp in hes_employee_queryset(tenant):
        row = _hes_row(tenant, emp)
        hq = _highest_qualification(emp)
        issue = _hes_validation(emp, row, hq)
        if emp.date_of_birth and emp.date_of_joining:
            row[-1] = emp.date_of_joining.year - emp.date_of_birth.year - (
                (emp.date_of_joining.month, emp.date_of_joining.day)
                < (emp.date_of_birth.month, emp.date_of_birth.day))
        row[-5] = issue if issue != "OK" else ""  # System Comments, not HEC Comments
        row[-2] = len(HES_HEADERS)
        rows.append(row)
        validation.append([emp.p_no, emp.full_name, issue, getattr(emp.org_unit, "name", "")])
    return _workbook_response(f"HES-Faculty-Detail-{tenant.code}.xlsx", [
        ("Faculty Detail 2023-2025", HES_HEADERS, rows),
        ("Validation", ["P.No", "Name", "Validation result", "Department"], validation),
    ])


def _cv_context(employee):
    """Verified datapool projection shared by HTML/PDF/DOCX CV outputs."""
    emp = employee
    verified = {"status": "VERIFIED"}
    def rows(manager, fields):
        return [
            {f: getattr(x, f, "") for f in fields}
            for x in manager.filter(**verified).order_by("-year")
        ] if hasattr(manager, "filter") else []
    return {
        "e": emp,
        "qualifications": emp.qualifications.all().order_by("-year"),
        "experiences": emp.experiences.all().order_by("-from_date"),
        "teaching": rows(emp.teaching, ["course_code", "course_title", "program", "term", "year", "credit_hours"]),
        "publications": rows(emp.publications, ["title", "journal", "year", "impact_factor", "hec_category", "doi"]),
        "supervisions": rows(emp.supervisions, ["student_name", "level", "thesis_title", "produced", "year"]),
        "grants": rows(emp.grants, ["title", "funding_agency", "amount_million", "role", "year"]),
        "awards": rows(emp.awards, ["title", "body", "level", "year"]),
        "service": rows(emp.prof_service, ["kind", "title", "detail", "year"]),
        "development": rows(emp.faculty_dev, ["title", "organizer", "days", "year"]),
    }


def faculty_cv_html(employee, format="academic"):
    """Printable faculty CV assembled across verified pool domains."""
    context = _cv_context(employee)
    template = {
        "academic": "core/faculty_cv.html",
        "compact": "core/faculty_cv_compact.html",
        "dossier": "core/faculty_cv_dossier.html",
    }.get(format, "core/faculty_cv.html")
    context["format"] = format
    return render_to_string(template, context)


def faculty_cv_html_response(employee, format="academic"):
    return HttpResponse(faculty_cv_html(employee, format), content_type="text/html; charset=utf-8")


def faculty_cv_docx_response(employee, format="academic"):
    """Editable Word CV generated from the same verified datapool projection."""
    from docx import Document
    from docx.shared import Inches, Pt

    ctx = _cv_context(employee)
    emp = employee
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = sec.bottom_margin = Inches(0.65)
    sec.left_margin = sec.right_margin = Inches(0.7)
    styles = doc.styles
    styles["Normal"].font.name = "Calibri"
    styles["Normal"].font.size = Pt(10)

    title = doc.add_heading(emp.full_name, 0)
    title.alignment = 1
    subtitle = doc.add_paragraph()
    subtitle.alignment = 1
    subtitle.add_run(" · ".join(str(x) for x in [
        emp.get_designation_display() if hasattr(emp, "get_designation_display") else emp.designation,
        getattr(emp.org_unit, "name", ""), getattr(emp.faculty, "name", ""), emp.official_email or "",
    ] if x))
    doc.add_paragraph(f"Generated from the verified faculty datapool · {format} format").italic = True

    def table(headers, rows):
        if not rows:
            doc.add_paragraph("No verified records.").italic = True
            return
        t = doc.add_table(rows=1, cols=len(headers))
        t.style = "Table Grid"
        for i, h in enumerate(headers):
            t.rows[0].cells[i].text = h
        for row in rows:
            cells = t.add_row().cells
            for i, v in enumerate(row):
                cells[i].text = "" if v is None else str(v)

    def model_rows(items, fields):
        return [[getattr(x, f, "") for f in fields] for x in items]

    def add_rows_section(name, headers, rows, fields):
        doc.add_heading(name, level=1)
        table(headers, [[r.get(f, "") for f in fields] for r in rows])

    if format == "compact":
        doc.add_heading("Profile summary", level=1)
        doc.add_paragraph(
            f"{len(ctx['publications'])} verified publications · {len(ctx['grants'])} verified grants · "
            f"{len(ctx['supervisions'])} verified supervisions · {len(ctx['teaching'])} verified teaching rows")
        add_rows_section("Selected publications", ["Title", "Journal", "Year"], ctx["publications"][:8], ["title", "journal", "year"])
        doc.add_heading("Qualifications", level=1)
        table(["Degree", "Institute", "Year"], model_rows(ctx["qualifications"], ["degree", "institute", "year"]))
    else:
        doc.add_heading("Qualifications", level=1)
        table(["Degree", "Institute", "Year"], model_rows(ctx["qualifications"], ["degree", "institute", "year"]))
        doc.add_heading("Experience", level=1)
        table(["Organization", "Post", "From", "To"], model_rows(ctx["experiences"], ["organization", "post", "from_date", "to_date"]))
        add_rows_section("Teaching", ["Course", "Title", "Program", "Term", "Year", "CH"], ctx["teaching"], ["course_code", "course_title", "program", "term", "year", "credit_hours"])
        add_rows_section("Publications", ["Title", "Journal", "Year", "IF", "HEC", "DOI"], ctx["publications"], ["title", "journal", "year", "impact_factor", "hec_category", "doi"])
        add_rows_section("Supervision", ["Student", "Level", "Thesis", "Produced", "Year"], ctx["supervisions"], ["student_name", "level", "thesis_title", "produced", "year"])
        add_rows_section("Research grants", ["Title", "Agency", "Amount (m)", "Role", "Year"], ctx["grants"], ["title", "funding_agency", "amount_million", "role", "year"])
        if format == "academic":
            add_rows_section("Awards", ["Title", "Body", "Scope", "Year"], ctx["awards"], ["title", "body", "level", "year"])
            add_rows_section("Professional service", ["Kind", "Title", "Detail", "Year"], ctx["service"], ["kind", "title", "detail", "year"])
            add_rows_section("Faculty development", ["Title", "Organizer", "Days", "Year"], ctx["development"], ["title", "organizer", "days", "year"])

    buf = BytesIO()
    doc.save(buf)
    safe = emp.full_name.replace(" ", "-")[:60]
    resp = HttpResponse(buf.getvalue(), content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    resp["Content-Disposition"] = f'attachment; filename="CV-{format}-{safe}.docx"'
    return resp


def faculty_cv_output_response(employee, format="academic", output="pdf"):
    if output == "html":
        return faculty_cv_html_response(employee, format)
    if output == "docx":
        return faculty_cv_docx_response(employee, format)
    return faculty_cv_pdf_response(employee, format)


def faculty_cv_pdf_response(employee, format="academic"):
    from weasyprint import HTML
    html = faculty_cv_html(employee, format)
    pdf = HTML(string=html).write_pdf()
    safe = employee.full_name.replace(" ", "-")[:60]
    resp = HttpResponse(pdf, content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="CV-{format}-{safe}.pdf"'
    return resp


def _workbook_response(filename, sheets):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    wb.remove(wb.active)
    for title, headers, rows in sheets:
        ws = wb.create_sheet(title[:31])
        ws.append(headers)
        for cell in ws[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="1F4E78")
        for row in rows:
            ws.append(row)
        ws.freeze_panes = "A2"
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = min(45, max(len(str(c.value or "")) for c in col) + 2)
    buf = BytesIO()
    wb.save(buf)
    resp = HttpResponse(buf.getvalue(), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    return resp


def qec_self_assessment_response(tenant):
    """QEC program self-assessment projection: course-file completeness,
    student evaluation coverage, and CLO→PLO attainment."""
    from apps.oric.models import CourseCLO, CourseFile
    files = CourseFile.all_objects.filter(tenant=tenant, status="VERIFIED").select_related(
        "employee", "teaching_assignment").order_by("program", "year", "term")
    clos = list(CourseCLO.all_objects.filter(tenant=tenant, status="VERIFIED").select_related("course_file"))
    clo_by_cf = {}
    for clo in clos:
        clo_by_cf.setdefault(str(clo.course_file_id), []).append(clo)
    course_rows, programs = [], {}
    for cf in files:
        ta = cf.teaching_assignment
        cclos = clo_by_cf.get(str(cf.id), [])
        avg_att = round(sum(float(x.attainment_percent or 0) for x in cclos) / len(cclos), 1) if cclos else ""
        missing = []
        if not cf.description: missing.append("description")
        if not cf.assessment_tools: missing.append("assessments")
        if not cf.question_papers_url: missing.append("papers")
        if not cf.best_answers_url or not cf.worst_answers_url or not cf.average_answers_url: missing.append("answer samples")
        if not cclos: missing.append("CLO/PLO")
        row = [
            cf.program or getattr(ta, "program", ""), getattr(ta, "course_code", ""), getattr(ta, "course_title", ""),
            cf.employee.full_name, cf.term or getattr(ta, "term", ""), cf.year, cf.completeness(),
            cf.feedback_score or "", cf.feedback_responses or "", len(cclos), avg_att, ", ".join(missing),
        ]
        course_rows.append(row)
        p = programs.setdefault(row[0] or "Unspecified", {"courses": 0, "complete": 0, "feedback": [], "att": []})
        p["courses"] += 1; p["complete"] += cf.completeness()
        if cf.feedback_score is not None: p["feedback"].append(float(cf.feedback_score))
        if avg_att != "": p["att"].append(avg_att)
    program_rows = [[
        name, x["courses"], round(x["complete"] / x["courses"], 1),
        round(sum(x["feedback"]) / len(x["feedback"]), 1) if x["feedback"] else "",
        round(sum(x["att"]) / len(x["att"]), 1) if x["att"] else "",
    ] for name, x in sorted(programs.items())]
    clo_rows = [[
        x.course_file.program if x.course_file else "", x.code, x.description, x.taxonomy_level,
        x.plo_code, x.weight_percent, x.attainment_percent or "", x.employee.full_name, x.year,
    ] for x in clos]
    return _workbook_response(f"QEC-Self-Assessment-{tenant.code}.xlsx", [
        ("Program summary", ["Program", "Verified course files", "Avg completeness %", "Avg student feedback", "Avg CLO attainment %"], program_rows),
        ("Course files", ["Program", "Course", "Title", "Teacher", "Term", "Year", "Completeness %", "Feedback", "Responses", "CLO count", "Avg attainment", "Missing evidence"], course_rows),
        ("CLO-PLO attainment", ["Program", "CLO", "Description", "Taxonomy", "PLO", "Weight %", "Attainment %", "Teacher", "Year"], clo_rows),
    ])


def ripe_portfolio_response(tenant):
    """RIPE/IPES institutional portfolio projection: faculty distribution,
    qualifications, taught enrollment and proxy ratios by department."""
    from apps.people.models import Employee
    rows, summary = [], {}
    from apps.people.models import ACADEMIC_DESIGNATIONS
    for emp in Employee.all_objects.filter(tenant=tenant, is_active=True, designation__in=ACADEMIC_DESIGNATIONS).select_related("org_unit", "faculty").prefetch_related("qualifications", "teaching"):
        dept = getattr(emp.org_unit, "name", "Unassigned")
        hq = _highest_qualification(emp)
        taught_enrollment = sum(int(x.enrollment or 0) for x in emp.teaching.filter(status="VERIFIED"))
        enrollment = taught_enrollment
        x = summary.setdefault(dept, {"faculty": 0, "phd": 0, "ms": 0, "full": 0, "part": 0, "enrollment": 0})
        x["faculty"] += 1; x["enrollment"] += enrollment
        dt = _degree_type(hq) if hq else ""
        if dt == "PHD": x["phd"] += 1
        elif dt in ("MS", "MPHIL"): x["ms"] += 1
        x["full" if emp.appointment_type != "OTHER_STAFF" else "part"] += 1
        rows.append([dept, emp.p_no, emp.full_name, emp.designation, emp.appointment_type, dt, hq.institute if hq else "", hq.year if hq else "", enrollment])
    # Prefer the canonical ProgramEnrollment register when present; taught-course
    # enrollment remains a fallback for tenants that have not populated it yet.
    from apps.org.models import ProgramEnrollment
    for pe in ProgramEnrollment.all_objects.filter(tenant=tenant).select_related("program__org_unit"):
        dept = getattr(pe.program.org_unit, "name", "Unassigned")
        x = summary.setdefault(dept, {"faculty": 0, "phd": 0, "ms": 0, "full": 0, "part": 0, "enrollment": 0})
        x["enrollment"] = max(x["enrollment"], pe.enrolled)
    summary_rows = [[
        dept, x["faculty"], x["full"], x["part"], x["phd"], x["ms"], x["enrollment"],
        round(x["enrollment"] / x["faculty"], 1) if x["faculty"] else "",
    ] for dept, x in sorted(summary.items())]
    return _workbook_response(f"RIPE-Portfolio-{tenant.code}.xlsx", [
        ("Department portfolio", ["Department", "Faculty", "Full time", "Part/visiting", "PhD", "MS/MPhil", "Taught enrollment", "Enrollment/Faculty"], summary_rows),
        ("Faculty detail", ["Department", "P.No", "Name", "Designation", "Employment type", "Highest degree", "Institute", "Year", "Taught enrollment"], rows),
    ])


def pree_program_review_response(tenant):
    """PSG-2023 PREE program-level review workbook.

    This is deliberately structured around the eight PREE standards. Numeric
    evidence comes from verified datapool rows; narrative judgments come from
    ProgramSelfAssessment / AssessmentCriterionResult rows entered by QEC.
    """
    from apps.org.models import (
        AcademicProgram, CorrectiveAction, ProgramEnrollment,
    )
    from apps.oric.models import CourseFile

    standards = [
        "Programme mission, objectives and outcomes",
        "Curriculum design and organisation",
        "Subject-specific facilities",
        "Student advising and counselling",
        "Teaching faculty/staff",
        "Institutional policies and process control",
        "Institutional support and facilities",
        "Institutional general requirements",
    ]
    programs = list(AcademicProgram.all_objects.filter(tenant=tenant).select_related("org_unit").prefetch_related(
        "plos", "courses", "enrollments", "self_assessments__criteria", "self_assessments__corrective_actions"))
    program_rows, standard_rows, enrollment_rows, action_rows = [], [], [], []
    for p in programs:
        enrollments = list(p.enrollments.all().order_by("-year", "term"))
        assessments = list(p.self_assessments.all().order_by("-period_to"))
        latest = assessments[0] if assessments else None
        from django.db.models import Q
        cf_qs = CourseFile.all_objects.filter(tenant=tenant, status="VERIFIED").filter(
            Q(program__iexact=p.name) | Q(teaching_assignment__academic_program=p))
        cf_count = cf_qs.count()
        avg_complete = round(sum(cf.completeness() for cf in cf_qs) / cf_count, 1) if cf_count else ""
        enrolled = sum(x.enrolled for x in enrollments)
        passed = sum(x.passed_out for x in enrollments)
        program_rows.append([
            p.name, p.code, p.level, getattr(p.org_unit, "name", ""), "yes" if p.mission else "missing",
            "yes" if p.objectives else "missing", p.plos.count(), p.courses.count(), enrolled, passed,
            cf_count, avg_complete, latest.status if latest else "not started",
        ])
        for x in enrollments:
            enrollment_rows.append([p.name, x.year, x.term, x.enrolled, x.passed_out, x.male, x.female, x.phd_enrolled, x.ms_enrolled])
        criterion_by_no = {}
        if latest:
            criterion_by_no = {c.standard_number: c for c in latest.criteria.all()}
            for a in latest.corrective_actions.all():
                action_rows.append([p.name, a.action, a.owner_name, a.due_date, a.status, a.implementation_note, a.closure_evidence_url])
        for n, title in enumerate(standards, 1):
            c = criterion_by_no.get(n)
            auto = ""
            if n == 1:
                auto = f"Mission/objectives {'present' if p.mission and p.objectives else 'incomplete'}; {p.plos.count()} PLOs defined."
            elif n == 2:
                auto = f"{p.courses.count()} canonical courses; {cf_count} verified course files; avg completeness {avg_complete or 'n/a'}%."
            elif n == 5:
                auto = f"Department faculty evidence is available in the institutional portfolio; {enrolled} students enrolled in captured periods."
            standard_rows.append([
                p.name, latest.period_to if latest else "", n, title,
                c.rating if c else "not assessed", c.strengths if c else "", c.weaknesses if c else "",
                c.evidence_summary if c else auto,
            ])
    return _workbook_response(f"PREE-Program-Review-{tenant.code}.xlsx", [
        ("Programs", ["Program", "Code", "Level", "Department", "Mission", "Objectives", "PLOs", "Courses", "Enrolled", "Passout", "Verified course files", "Avg file completeness", "Assessment status"], program_rows),
        ("PREE standards", ["Program", "Period end", "Std #", "Standard", "Rating", "Strengths", "Weaknesses", "Evidence summary"], standard_rows),
        ("Enrollment", ["Program", "Year", "Term", "Enrolled", "Passout", "Male", "Female", "PhD enrolled", "MS enrolled"], enrollment_rows),
        ("Corrective actions", ["Program", "Action", "Owner", "Due", "Status", "Implementation note", "Closure evidence"], action_rows),
    ])


def pree_portfolio_response(tenant):
    """Backward-compatible alias for the earlier institutional extract."""
    return ripe_portfolio_response(tenant)


def tts_dossier_response(employee):
    """TTS appointment/promotion evidence dossier PDF — eligibility evidence,
    not a decision engine. Discipline-specific minima remain authority judgment."""
    from django.utils import timezone
    from weasyprint import HTML
    five = timezone.now().year - 5
    pubs = employee.publications.filter(status="VERIFIED", hec_recognized=True)
    sup = employee.supervisions.filter(status="VERIFIED")
    exp_years = 0
    for x in employee.experiences.filter(hec_recognized=True):
        if x.from_date:
            end = x.to_date or timezone.now().date()
            exp_years += max(0, (end - x.from_date).days) / 365.25
    metrics = {
        "Post-PhD / relevant experience": round(exp_years, 1),
        "HEC-recognized publications": pubs.count(),
        "HEC-recognized publications, last 5 years": pubs.filter(year__gte=five).count(),
        "PhD produced": sup.filter(level="PHD", produced=True).count(),
        "MS produced": sup.filter(level="MS", produced=True).count(),
        "Post-doc months": sum(q.postdoc_months or 0 for q in employee.qualifications.all()),
    }
    sections = "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in [
        ("Highest qualification", "; ".join(f"{q.degree} — {q.institute} ({q.year or ''})" for q in employee.qualifications.all()) or "—"),
        ("Post-PhD / relevant experience", f"{metrics['Post-PhD / relevant experience']} years in HEC-recognized rows"),
        ("HEC-recognized publications", metrics["HEC-recognized publications"]),
        ("HEC-recognized publications, last 5 years", metrics["HEC-recognized publications, last 5 years"]),
        ("PhD produced / ongoing", f"{metrics['PhD produced']} / {sup.filter(level='PHD', produced=False).count()}"),
        ("MS produced / ongoing", f"{metrics['MS produced']} / {sup.filter(level='MS', produced=False).count()}"),
        ("Post-doc months", metrics["Post-doc months"]),
    ])
    from apps.org.models import TtsEligibilityRule
    rule = TtsEligibilityRule.all_objects.filter(
        tenant=employee.tenant, designation=employee.designation, active=True,
    ).order_by("discipline", "-version").first()
    rule_rows = ""
    if rule:
        checks = [
            ("HEC publications", metrics["HEC-recognized publications"], rule.min_hec_publications),
            ("Last-5-years publications", metrics["HEC-recognized publications, last 5 years"], rule.min_last5_publications),
            ("Post-PhD years", metrics["Post-PhD / relevant experience"], float(rule.min_post_phd_years)),
            ("Post-doc months", metrics["Post-doc months"], rule.min_postdoc_months),
            ("PhD produced", metrics["PhD produced"], rule.min_phd_produced),
            ("MS produced", metrics["MS produced"], rule.min_ms_produced),
        ]
        rule_rows = "".join(
            f"<tr><td>{escape(label)}</td><td>{actual}</td><td>{required}</td><td>{'met' if actual >= required else 'gap'}</td></tr>"
            for label, actual, required in checks
        )
        rule_rows = f"<h2>Configurable TTS rule check — {escape(rule.version)}</h2><table><tr><th>Criterion</th><th>Evidence</th><th>Minimum</th><th>Status</th></tr>{rule_rows}</table>"
    else:
        rule_rows = "<p><small>No tenant-configured TTS rule exists for this designation; this is an evidence dossier only.</small></p>"
    pub_items = "".join(f"<li>{escape(p.title)} — {escape(p.journal)} ({p.year})</li>" for p in pubs.order_by("-year"))
    html = f"""<html><head><style>@page{{size:A4;margin:18mm}}body{{font-family:DejaVu Sans;font-size:10.5pt}}td{{padding:4px;border-bottom:1px solid #ddd}}h1{{font-size:20pt}}h2{{font-size:12pt;text-transform:uppercase}}</style></head><body>
    <h1>{escape(employee.full_name)}</h1><p>TTS evidence dossier · generated from verified datapool records</p>
    <h2>Eligibility evidence</h2><table width="100%">{sections}</table>
    {rule_rows}
    <h2>HEC-recognized publications</h2><ul>{pub_items or '<li>No verified HEC-recognized publications recorded.</li>'}</ul>
    <p><small>Discipline-specific thresholds must still be confirmed by the appointing authority against current HEC criteria.</small></p></body></html>"""
    pdf = HTML(string=html).write_pdf()
    safe = employee.full_name.replace(" ", "-")[:60]
    resp = HttpResponse(pdf, content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="TTS-Dossier-{safe}.pdf"'
    return resp
