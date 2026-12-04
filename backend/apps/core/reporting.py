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
