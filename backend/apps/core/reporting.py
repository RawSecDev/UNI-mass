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
    return a.post.name if a and a.post else ""


def hes_faculty_rows(tenant):
    """Rows exactly under the HEC Faculty Detail 2023-24/2024-25 header order."""
    from apps.people.models import Employee
    for emp in Employee.all_objects.filter(tenant=tenant, is_active=True).select_related(
        "org_unit", "faculty", "user").prefetch_related("qualifications").order_by("p_no"):
        hq = _highest_qualification(emp)
        designation = emp.get_designation_display() if hasattr(emp, "get_designation_display") else emp.designation
        scale = "TTS" if emp.appointment_type == "TTS" else f"BPS-{emp.bps_grade}" if emp.bps_grade else "BPS"
        working = "Working" if emp.is_active else "Relieved/Retired"
        yield [
            tenant.code, tenant.name, "Main Campus", "", getattr(emp.org_unit, "name", ""),
            str(emp.org_unit_id or ""), getattr(emp.faculty, "name", ""), emp.full_name,
            emp.gender.title(), (emp.cnic or "").replace("-", ""), "", emp.official_email, emp.cell,
            emp.nationality or "Pakistani", designation, "", _current_additional_charge(emp),
            _degree_type(hq) if hq else "", hq.degree if hq else "", hq.year if hq else "",
            hq.field if hq else "", hq.institute if hq else "", "Full Time", scale,
            emp.date_of_birth, emp.date_of_joining, emp.retirement_or_contract_expiry,
            working, working, "", "", "", "", "",
        ]


def hes_xlsx_response(tenant):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = "Faculty Detail 2023-2025"
    ws.append(HES_HEADERS)
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E78")
    for row in hes_faculty_rows(tenant):
        ws.append(row)
    for col in ws.columns:
        width = min(48, max(len(str(c.value or "")) for c in col) + 2)
        ws.column_dimensions[col[0].column_letter].width = width
    ws.freeze_panes = "A2"
    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    resp = HttpResponse(
        buf.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    resp["Content-Disposition"] = f'attachment; filename="HES-Faculty-Detail-{tenant.code}.xlsx"'
    return resp


def faculty_cv_html(employee):
    """A complete, printable faculty CV assembled across pool domains."""
    emp = employee
    verified = {"status": "VERIFIED"}
    def rows(manager, fields):
        return [
            {f: getattr(x, f, "") for f in fields}
            for x in manager.filter(**verified).order_by("-year")
        ] if hasattr(manager, "filter") else []

    context = {
        "e": emp,
        "qualifications": emp.qualifications.all().order_by("-year"),
        "experiences": emp.experiences.all().order_by("-from_date"),
        "teaching": rows(emp.teaching, ["course_code", "course_title", "program", "term", "year", "credit_hours"]),
        "publications": rows(emp.publications, ["title", "journal", "year", "impact_factor", "hec_category", "doi"]),
        "supervisions": rows(emp.supervisions, ["student_name", "level", "thesis_title", "produced", "year"]),
        "grants": rows(emp.grants, ["title", "funding_agency", "amount_million", "role", "year"]),
        "awards": rows(emp.awards, ["title", "awarding_body", "scope", "year"]),
        "service": rows(emp.prof_service, ["kind", "title", "detail", "year"]),
        "development": rows(emp.faculty_dev, ["title", "organizer", "days", "year"]),
    }
    return render_to_string("core/faculty_cv.html", context)


def faculty_cv_pdf_response(employee):
    from weasyprint import HTML
    html = faculty_cv_html(employee)
    pdf = HTML(string=html).write_pdf()
    safe = employee.full_name.replace(" ", "-")[:60]
    resp = HttpResponse(pdf, content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="CV-{safe}.pdf"'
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


def pree_portfolio_response(tenant):
    """PREE/IPES portfolio projection: faculty distribution, qualifications,
    teaching enrollment and proxy student/faculty ratios by department."""
    from apps.people.models import Employee
    rows, summary = [], {}
    for emp in Employee.all_objects.filter(tenant=tenant, is_active=True).select_related("org_unit", "faculty").prefetch_related("qualifications", "teaching"):
        dept = getattr(emp.org_unit, "name", "Unassigned")
        hq = _highest_qualification(emp)
        enrollment = sum(int(x.enrollment or 0) for x in emp.teaching.filter(status="VERIFIED"))
        x = summary.setdefault(dept, {"faculty": 0, "phd": 0, "ms": 0, "full": 0, "part": 0, "enrollment": 0})
        x["faculty"] += 1; x["enrollment"] += enrollment
        dt = _degree_type(hq) if hq else ""
        if dt == "PHD": x["phd"] += 1
        elif dt in ("MS", "MPHIL"): x["ms"] += 1
        x["full" if emp.appointment_type != "OTHER_STAFF" else "part"] += 1
        rows.append([dept, emp.p_no, emp.full_name, emp.designation, emp.appointment_type, dt, hq.institute if hq else "", hq.year if hq else "", enrollment])
    summary_rows = [[
        dept, x["faculty"], x["full"], x["part"], x["phd"], x["ms"], x["enrollment"],
        round(x["enrollment"] / x["faculty"], 1) if x["faculty"] else "",
    ] for dept, x in sorted(summary.items())]
    return _workbook_response(f"PREE-Portfolio-{tenant.code}.xlsx", [
        ("Department portfolio", ["Department", "Faculty", "Full time", "Part/visiting", "PhD", "MS/MPhil", "Taught enrollment", "Enrollment/Faculty"], summary_rows),
        ("Faculty detail", ["Department", "P.No", "Name", "Designation", "Employment type", "Highest degree", "Institute", "Year", "Taught enrollment"], rows),
    ])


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
    sections = "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in [
        ("Highest qualification", "; ".join(f"{q.degree} — {q.institute} ({q.year or ''})" for q in employee.qualifications.all()) or "—"),
        ("Post-PhD / relevant experience", f"{exp_years:.1f} years in HEC-recognized rows"),
        ("HEC-recognized publications", pubs.count()),
        ("HEC-recognized publications, last 5 years", pubs.filter(year__gte=five).count()),
        ("PhD produced / ongoing", f"{sup.filter(level='PHD', produced=True).count()} / {sup.filter(level='PHD', produced=False).count()}"),
        ("MS produced / ongoing", f"{sup.filter(level='MS', produced=True).count()} / {sup.filter(level='MS', produced=False).count()}"),
        ("Post-doc months", sum(q.postdoc_months or 0 for q in employee.qualifications.all())),
    ])
    pub_items = "".join(f"<li>{escape(p.title)} — {escape(p.journal)} ({p.year})</li>" for p in pubs.order_by("-year"))
    html = f"""<html><head><style>@page{{size:A4;margin:18mm}}body{{font-family:DejaVu Sans;font-size:10.5pt}}td{{padding:4px;border-bottom:1px solid #ddd}}h1{{font-size:20pt}}h2{{font-size:12pt;text-transform:uppercase}}</style></head><body>
    <h1>{escape(employee.full_name)}</h1><p>TTS evidence dossier · generated from verified datapool records</p>
    <h2>Eligibility evidence</h2><table width="100%">{sections}</table>
    <h2>HEC-recognized publications</h2><ul>{pub_items or '<li>No verified HEC-recognized publications recorded.</li>'}</ul>
    <p><small>Discipline-specific thresholds must still be confirmed by the appointing authority against current HEC criteria.</small></p></body></html>"""
    pdf = HTML(string=html).write_pdf()
    safe = employee.full_name.replace(" ", "-")[:60]
    resp = HttpResponse(pdf, content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="TTS-Dossier-{safe}.pdf"'
    return resp
