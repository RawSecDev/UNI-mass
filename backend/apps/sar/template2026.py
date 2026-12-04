"""SAR-2026 proforma (science faculties) encoded as template data.

Faithful to the UAF proforma doc: sections A–G, all parameters, weights, caps,
roles and rules. Nothing is hard-coded in the engine — this data drives it.
"""

TPL_NAME = "SAR-2026 (Science Faculties)"
DOC_TYPE = "SAR"

# org codes that get the Math & Stat variant (B:10 / E:10 instead of 15/5)
MATHSTAT_VARIANT = {"alt_max_org_codes": ["MATHSTAT", "MATH", "STAT"]}

SECTIONS = [
    {
        "key": "A",
        "title": "Academics (Teaching and Supervision)",
        "order": 1,
        "max_marks": 40,
        "parameters": [
            # A1 Teaching — max 25
            {"key": "a1_approved_hours", "label": "Approved credit hours (program requirement)",
             "field_type": "NUMBER", "order": 1, "group": "A1",
             "data_source": "MANUAL", "is_input_only": True},
            {"key": "a1_teaching", "label": "Credit hours taught / approved credit hours × 18",
             "field_type": "COUNT_WEIGHT", "order": 2, "group": "A1",
             "data_source": "ACTIVITY", "source_spec": {"model": "TeachingAssignment", "aggregate": "sum", "aggregate_field": "credit_hours"},
             "weight": 18,
             "rule": {"formula": "ratio", "divisor_param": "a1_approved_hours", "cap_score": 18},
             "verifier_role": "HOD",
             "note": "Special problems & seminars excluded. 3-contact-hour practicals count 1.5 credit hrs."},
            {"key": "a1_lms", "label": "Study material of all courses (Spring & Winter) on LMS",
             "field_type": "NUMBER", "order": 3, "group": "A1", "weight": 1, "cap": 1,
             "data_source": "AUTHORITY", "verifier_role": "HOD"},
            {"key": "a1_obe_file", "label": "Course files complete per OBE format",
             "field_type": "NUMBER", "order": 4, "group": "A1", "weight": 1, "cap": 1,
             "data_source": "AUTHORITY", "verifier_role": "HOD"},
            {"key": "a1_clo", "label": "Midterm/final/quizzes/assignments cover whole course content & CLOs",
             "field_type": "NUMBER", "order": 5, "group": "A1", "weight": 1, "cap": 1,
             "data_source": "AUTHORITY", "verifier_role": "HOD"},
            {"key": "a1_benchmark", "label": "Course contents improved via benchmarking with renowned HEI",
             "field_type": "NUMBER", "order": 6, "group": "A1", "weight": 1, "cap": 1,
             "data_source": "AUTHORITY", "verifier_role": "HOD"},
            {"key": "a1_activity_learning", "label": "Activity-based learning practiced, evidence on LMS",
             "field_type": "NUMBER", "order": 7, "group": "A1", "weight": 1, "cap": 1,
             "data_source": "AUTHORITY", "verifier_role": "HOD"},
            {"key": "a1_student_eval", "label": "Students' evaluation / QEC report",
             "field_type": "NUMBER", "order": 8, "group": "A1", "weight": 2, "cap": 2,
             "data_source": "AUTHORITY", "verifier_role": "HOD"},
            # A2 Supervision — max 15
            {"key": "a2_phd_prod_sup", "label": "PhD theses produced — Supervisor",
             "field_type": "COUNT_WEIGHT", "order": 9, "group": "A2",
             "data_source": "ACTIVITY", "source_spec": {"model": "Supervision", "level": "PHD", "role": "SUPERVISOR", "produced": True, "produced_gate": True},
             "weight": 4},
            {"key": "a2_phd_prod_co", "label": "PhD theses produced — Co-supervisor",
             "field_type": "COUNT_WEIGHT", "order": 10, "group": "A2",
             "data_source": "ACTIVITY", "source_spec": {"model": "Supervision", "level": "PHD", "role": "CO_SUPERVISOR", "produced": True, "produced_gate": True},
             "weight": 3},
            {"key": "a2_phd_prod_mem", "label": "PhD theses produced — Member",
             "field_type": "COUNT_WEIGHT", "order": 11, "group": "A2",
             "data_source": "ACTIVITY", "source_spec": {"model": "Supervision", "level": "PHD", "role": "member", "produced": True, "produced_gate": True},
             "weight": 1},
            {"key": "a2_phd_on_sup", "label": "PhD ongoing (post-comprehensive) — Supervisor",
             "field_type": "COUNT_WEIGHT", "order": 12, "group": "A2",
             "data_source": "ACTIVITY", "source_spec": {"model": "Supervision", "level": "PHD", "role": "SUPERVISOR", "produced": False, "comprehensive_required": True},
             "weight": 2},
            {"key": "a2_phd_on_co", "label": "PhD ongoing — Co-supervisor",
             "field_type": "COUNT_WEIGHT", "order": 13, "group": "A2",
             "data_source": "ACTIVITY", "source_spec": {"model": "Supervision", "level": "PHD", "role": "CO_SUPERVISOR", "produced": False, "comprehensive_required": True},
             "weight": 1},
            {"key": "a2_phd_on_mem", "label": "PhD ongoing — Member",
             "field_type": "COUNT_WEIGHT", "order": 14, "group": "A2",
             "data_source": "ACTIVITY", "source_spec": {"model": "Supervision", "level": "PHD", "role": "member", "produced": False, "comprehensive_required": True},
             "weight": 0.5, "cap": 3},
            {"key": "a2_ms_prod_sup_plain", "label": "MS/M.Phil theses produced — Supervisor (no student article)",
             "field_type": "COUNT_WEIGHT", "order": 15, "group": "A2",
             "data_source": "ACTIVITY", "source_spec": {"model": "Supervision", "level": "MS", "role": "SUPERVISOR", "produced": True, "student_published_article": False, "produced_gate": True},
             "weight": 2},
            {"key": "a2_ms_prod_sup_pub", "label": "MS/M.Phil theses produced — Supervisor (student article in ISSN journal; not claimable in D)",
             "field_type": "COUNT_WEIGHT", "order": 16, "group": "A2",
             "data_source": "ACTIVITY", "source_spec": {"model": "Supervision", "level": "MS", "role": "SUPERVISOR", "produced": True, "student_published_article": True, "produced_gate": True, "student_article_required": True},
             "weight": 2.5},
            {"key": "a2_ms_prod_co", "label": "MS/M.Phil theses produced — Co-supervisor",
             "field_type": "COUNT_WEIGHT", "order": 17, "group": "A2",
             "data_source": "ACTIVITY", "source_spec": {"model": "Supervision", "level": "MS", "role": "CO_SUPERVISOR", "produced": True, "produced_gate": True},
             "weight": 1},
            {"key": "a2_ms_prod_mem", "label": "MS/M.Phil theses produced — Member",
             "field_type": "COUNT_WEIGHT", "order": 18, "group": "A2",
             "data_source": "ACTIVITY", "source_spec": {"model": "Supervision", "level": "MS", "role": "member", "produced": True, "produced_gate": True},
             "weight": 0.5, "cap": 3},
            {"key": "a2_seminar", "label": "Seminar / special problem — Supervisor",
             "field_type": "COUNT_WEIGHT", "order": 19, "group": "A2",
             "data_source": "ACTIVITY", "source_spec": {"model": "Supervision", "level": "SEMINAR"},
             "weight": 1, "cap": 2},
            {"key": "a2_fyp", "label": "FYP / capstone (undergraduate) — Supervisor/advisor",
             "field_type": "COUNT_WEIGHT", "order": 20, "group": "A2",
             "data_source": "ACTIVITY", "source_spec": {"model": "Supervision", "level": "FYP"},
             "weight": 1, "cap": 5,
             "rule": {"extended_cap": 10, "when": "fewer_than_4_postgrad", "fyp_formula": True, "formula_cap": 15}},
        ],
    },
    {
        "key": "B",
        "title": "Research and Consultancy",
        "order": 2,
        "max_marks": 15,
        "rule": dict(MATHSTAT_VARIANT, alt_max=10),
        "parameters": [
            {"key": "b1_pi_funding", "label": "Funding as PI — research/development projects (R&D component)",
             "field_type": "MONEY_MILLION", "order": 1,
             "data_source": "ACTIVITY", "source_spec": {"model": "ResearchGrant", "role": "PI", "status_year_in": ["EARNED", "ONGOING", "COMPLETED"], "require_fields": ["has_rd_component"], "dedupe_field": "grant_number"},
             "weight": 1},
            {"key": "b2_copi_funding", "label": "Funding as Co-PI — research/development projects",
             "field_type": "MONEY_MILLION", "order": 2,
             "data_source": "ACTIVITY", "source_spec": {"model": "ResearchGrant", "role": "CO_PI", "status_year_in": ["EARNED", "ONGOING", "COMPLETED"], "require_fields": ["has_rd_component"], "dedupe_field": "grant_number"},
             "weight": 0.25, "cap": 5},
            {"key": "b3_oric_screened", "label": "Competitive projects screened at ORIC, submitted to funder (PI only)",
             "field_type": "COUNT_WEIGHT", "order": 3,
             "data_source": "ACTIVITY", "source_spec": {"model": "Project", "oric_screened": True},
             "weight": 0.5, "cap": 2, "note": "Max 4 projects"},
            {"key": "b4_consultancy", "label": "UAF-approved consultancy / testing service funds (min 0.5M)",
             "field_type": "MONEY_MILLION", "order": 4,
             "data_source": "ACTIVITY", "source_spec": {"model": "ConsultancyAgreement", "min_amount": 0.5},
             "weight": 2},
            {"key": "b5_linkage", "label": "Academia–industry linkage project (MoU/agreement)",
             "field_type": "COUNT_WEIGHT", "order": 5,
             "data_source": "ACTIVITY", "source_spec": {"model": "IndustryLinkage"},
             "weight": 1},
            {"key": "b6_award_intl", "label": "Awards — international (govt/multilateral: UN, CGIAR, ICARDA, IOFS, OIC…)",
             "field_type": "COUNT_WEIGHT", "order": 6,
             "data_source": "ACTIVITY", "source_spec": {"model": "Award", "level": "INTERNATIONAL"},
             "weight": 5},
            {"key": "b7_award_natl", "label": "Awards — national (govt bodies: HEC, Pak Academy of Sciences, Presidential…)",
             "field_type": "COUNT_WEIGHT", "order": 7,
             "data_source": "ACTIVITY", "source_spec": {"model": "Award", "level": "NATIONAL"},
             "weight": 4, "cap": 4},
        ],
    },
    {
        "key": "C",
        "title": "Scaling-Up of Technology / Patents",
        "order": 3,
        "max_marks": 7,
        "parameters": [
            {"key": "c1_startup_lead", "label": "Faculty-led startup via BIC/NIC as lead/founder (turnover ≥0.25M)",
             "field_type": "COUNT_WEIGHT", "order": 1, "requires_evidence": True,
             "data_source": "ACTIVITY", "source_spec": {"model": "Startup", "role": "FOUNDER", "min_turnover": 0.25, "require_record_evidence": True},
             "weight": 3},
            {"key": "c2_startup_co", "label": "Startup via BIC/NIC as co-lead/co-founder (turnover ≥0.25M)",
             "field_type": "COUNT_WEIGHT", "order": 2, "requires_evidence": True,
             "data_source": "ACTIVITY", "source_spec": {"model": "Startup", "role": "CO_FOUNDER", "min_turnover": 0.25, "require_record_evidence": True},
             "weight": 2},
            {"key": "c3_startup_supervised", "label": "Supervised student-led startup",
             "field_type": "COUNT_WEIGHT", "order": 3, "requires_evidence": True,
             "data_source": "ACTIVITY", "source_spec": {"model": "Startup", "role": "SUPERVISOR", "require_record_evidence": True},
             "weight": 2},
            {"key": "c4_certified_ip", "label": "Patent/variety/breed/technology/product/trademark/genome — certified (main filer/PI only)",
             "field_type": "COUNT_WEIGHT", "order": 4,
             "data_source": "ACTIVITY", "source_spec": {"model": "Patent", "certified": True, "is_main_filer": True, "require_nonempty": ["application_number", "certifying_body"]},
             "weight": 7},
            {"key": "c5_submitted_ip", "label": "Patent/trademark submitted, ORIC-verified (main filer/PI)",
             "field_type": "COUNT_WEIGHT", "order": 5,
             "data_source": "ACTIVITY", "source_spec": {"model": "Patent", "certified": False, "is_main_filer": True, "require_nonempty": ["application_number"]},
             "weight": 1, "cap": 2},
            {"key": "c6_ncbi", "label": "NCBI-registered strains/sequence/gene/line",
             "field_type": "COUNT_WEIGHT", "order": 6,
             "data_source": "ACTIVITY", "source_spec": {"model": "Technology", "kind": "ncbi", "require_nonempty": ["ncbi_accession"]},
             "weight": 1, "cap": 4},
            {"key": "c7_policy_brief", "label": "Policy brief/report (verified by Center for Agri. Policy, Law & Governance)",
             "field_type": "COUNT_WEIGHT", "order": 7,
             "data_source": "ACTIVITY", "source_spec": {"model": "Technology", "kind": "policy_brief"},
             "weight": 1, "cap": 4},
        ],
    },
    {
        "key": "D",
        "title": "Publications",
        "order": 4,
        "max_marks": 13,
        "parameters": [
            {"key": "d1_if4_lead", "label": "Paper IF ≥ 4 — 1st/2nd/corresponding author",
             "field_type": "ROWS", "order": 1,
             "data_source": "ACTIVITY", "source_spec": {"model": "Publication", "if_min": 4, "position": "lead"},
             "weight": 6},
            {"key": "d1_if4_co", "label": "Paper IF ≥ 4 — co-author",
             "field_type": "ROWS", "order": 2,
             "data_source": "ACTIVITY", "source_spec": {"model": "Publication", "if_min": 4, "position": "co"},
             "weight": 3},
            {"key": "d2_if24_lead", "label": "Paper IF 2–<4 — 1st/corresponding author",
             "field_type": "ROWS", "order": 3,
             "data_source": "ACTIVITY", "source_spec": {"model": "Publication", "if_min": 2, "if_max": 4, "position": "lead"},
             "weight": 4},
            {"key": "d2_if24_co", "label": "Paper IF 2–<4 — co-author",
             "field_type": "ROWS", "order": 4,
             "data_source": "ACTIVITY", "source_spec": {"model": "Publication", "if_min": 2, "if_max": 4, "position": "co"},
             "weight": 2},
            {"key": "d3_if2_lead", "label": "Paper IF < 2 — 1st/corresponding author",
             "field_type": "ROWS", "order": 5,
             "data_source": "ACTIVITY", "source_spec": {"model": "Publication", "if_max": 2, "position": "lead"},
             "weight": 2, "cap": 4},
            {"key": "d3_if2_co", "label": "Paper IF < 2 — co-author",
             "field_type": "ROWS", "order": 6,
             "data_source": "ACTIVITY", "source_spec": {"model": "Publication", "if_max": 2, "position": "co"},
             "weight": 1, "cap": 4},
            {"key": "d4_nonif_lead", "label": "No-IF HEC-recognized journal — 1st/corresponding",
             "field_type": "ROWS", "order": 7,
             "data_source": "ACTIVITY", "source_spec": {"model": "Publication", "hec_only": True, "position": "lead"},
             "weight": 0.5, "cap": 3},
            {"key": "d4_nonif_co", "label": "No-IF HEC-recognized journal — co-author",
             "field_type": "ROWS", "order": 8,
             "data_source": "ACTIVITY", "source_spec": {"model": "Publication", "hec_only": True, "position": "co"},
             "weight": 0.25, "cap": 3},
            {"key": "d5_popular_lead", "label": "Popular/policy/editorial/commentary/brochure — 1st/corresponding",
             "field_type": "ROWS", "order": 9, "weight": 0.5, "cap": 2,
             "data_source": "ACTIVITY", "source_spec": {"model": "Publication", "pub_type": "POPULAR", "position": "lead"}},
            {"key": "d5_popular_co", "label": "Popular/policy/editorial/brochure — co-author",
             "field_type": "ROWS", "order": 10, "weight": 0.25, "cap": 2,
             "data_source": "ACTIVITY", "source_spec": {"model": "Publication", "pub_type": "POPULAR", "position": "co"}},
            {"key": "d6_abstracts", "label": "Abstracts",
             "field_type": "ROWS", "order": 11, "weight": 0.25, "cap": 1,
             "data_source": "ACTIVITY", "source_spec": {"model": "Publication", "pub_type": "ABSTRACT"}},
            {"key": "d7_book_foreign", "label": "Book/Manual (ISBN/ISSN/DOI) — foreign publisher",
             "field_type": "ROWS", "order": 12, "weight": 3, "cap": 3,
             "data_source": "ACTIVITY", "source_spec": {"model": "Publication", "pub_type": "BOOK", "foreign_publisher": True, "require_any_nonempty": ["isbn", "issn", "doi"]}},
            {"key": "d7_book_local", "label": "Book/Manual (ISBN/ISSN/DOI) — local publisher",
             "field_type": "ROWS", "order": 13, "weight": 1.5, "cap": 3,
             "data_source": "ACTIVITY", "source_spec": {"model": "Publication", "pub_type": "BOOK", "foreign_publisher": False, "require_any_nonempty": ["isbn", "issn", "doi"]}},
            {"key": "d8_chapters", "label": "Book chapters/booklet (ISBN/ISSN/DOI)",
             "field_type": "ROWS", "order": 14, "weight": 1, "cap": 3,
             "data_source": "ACTIVITY", "source_spec": {"model": "Publication", "pub_type": "BOOK_CHAPTER", "require_any_nonempty": ["isbn", "issn", "doi"]}},
        ],
    },
    {
        "key": "E",
        "title": "Outreach / Capacity Building / Community Services",
        "order": 5,
        "max_marks": 5,
        "rule": dict(MATHSTAT_VARIANT, alt_max=10),
        "parameters": [
            {"key": "e1_farm", "label": "On-farm demonstration / farm advisory (full crop cycle, report essential)",
             "field_type": "COUNT_WEIGHT", "order": 1, "weight": 4, "requires_evidence": True,
             "data_source": "ACTIVITY", "source_spec": {"model": "OutreachActivity", "kind": "farm", "require_record_evidence": True}},
            {"key": "e2_conf2_org_intl", "label": "≥2-day conference/workshop — organizer/convener/focal/patron/secretary (international*)",
             "field_type": "COUNT_WEIGHT", "order": 2, "weight": 4, "cap": 8,
             "data_source": "ACTIVITY", "source_spec": {"model": "OutreachActivity", "kind_in": ["event", "conference", "workshop", "symposium", "seminar"], "min_days": 2, "role": "organizer", "international": True}},
            {"key": "e2_conf2_org_natl", "label": "≥2-day conference/workshop — organizer etc. (national**)",
             "field_type": "COUNT_WEIGHT", "order": 3, "weight": 2, "cap": 4,
             "data_source": "ACTIVITY", "source_spec": {"model": "OutreachActivity", "kind_in": ["event", "conference", "workshop", "symposium", "seminar"], "min_days": 2, "role": "organizer", "national": True}},
            {"key": "e3_conf2_mem_intl", "label": "≥2-day event — committee member (international)",
             "field_type": "COUNT_WEIGHT", "order": 4, "weight": 2, "cap": 4,
             "data_source": "ACTIVITY", "source_spec": {"model": "OutreachActivity", "kind_in": ["event", "conference", "workshop", "symposium", "seminar"], "min_days": 2, "role": "member", "international": True}},
            {"key": "e3_conf2_mem_natl", "label": "≥2-day event — committee member (national)",
             "field_type": "COUNT_WEIGHT", "order": 5, "weight": 1, "cap": 2,
             "data_source": "ACTIVITY", "source_spec": {"model": "OutreachActivity", "kind_in": ["event", "conference", "workshop", "symposium", "seminar"], "min_days": 2, "role": "member", "national": True}},
            {"key": "e4_conf1_org_intl", "label": "1-day event — organizer etc. (international)",
             "field_type": "COUNT_WEIGHT", "order": 6, "weight": 2, "cap": 4,
             "data_source": "ACTIVITY", "source_spec": {"model": "OutreachActivity", "kind_in": ["event", "conference", "workshop", "symposium", "seminar"], "max_days": 1, "role": "organizer", "international": True}},
            {"key": "e4_conf1_org_natl", "label": "1-day event — organizer etc. (national)",
             "field_type": "COUNT_WEIGHT", "order": 7, "weight": 1, "cap": 2,
             "data_source": "ACTIVITY", "source_spec": {"model": "OutreachActivity", "kind_in": ["event", "conference", "workshop", "symposium", "seminar"], "max_days": 1, "role": "organizer", "national": True}},
            {"key": "e5_conf1_mem_intl", "label": "1-day event — committee member (international)",
             "field_type": "COUNT_WEIGHT", "order": 8, "weight": 1, "cap": 2,
             "data_source": "ACTIVITY", "source_spec": {"model": "OutreachActivity", "kind_in": ["event", "conference", "workshop", "symposium", "seminar"], "max_days": 1, "role": "member", "international": True}},
            {"key": "e5_conf1_mem_natl", "label": "1-day event — committee member (national)",
             "field_type": "COUNT_WEIGHT", "order": 9, "weight": 0.5, "cap": 1,
             "data_source": "ACTIVITY", "source_spec": {"model": "OutreachActivity", "kind_in": ["event", "conference", "workshop", "symposium", "seminar"], "max_days": 1, "role": "member", "national": True}},
            {"key": "e6_presentation_foreign", "label": "Oral/poster presentation, keynote, resource person — foreign",
             "field_type": "COUNT_WEIGHT", "order": 10, "weight": 2, "cap": 4,
             "data_source": "ACTIVITY", "source_spec": {"model": "OutreachActivity", "kind": "presentation", "international": True}},
            {"key": "e6_presentation_local", "label": "Oral/poster/keynote/resource person — local",
             "field_type": "COUNT_WEIGHT", "order": 11, "weight": 1, "cap": 4,
             "data_source": "ACTIVITY", "source_spec": {"model": "OutreachActivity", "kind": "presentation", "international": False}},
            {"key": "e7_webinar", "label": "Webinar organizer",
             "field_type": "COUNT_WEIGHT", "order": 12, "weight": 0.25, "cap": 2,
             "data_source": "ACTIVITY", "source_spec": {"model": "OutreachActivity", "kind": "webinar"}},
            {"key": "e8_trainings", "label": "Trainings/expo/short courses/field day/farmer day (university-approved)",
             "field_type": "COUNT_WEIGHT", "order": 13, "weight": 1, "cap": 2, "requires_evidence": True,
             "data_source": "ACTIVITY", "source_spec": {"model": "OutreachActivity", "kind": "training", "require_nonempty": ["approval_ref"], "require_record_evidence": True}},
            {"key": "e9_sponsored", "label": "Organizing privately sponsored events",
             "field_type": "COUNT_WEIGHT", "order": 14, "weight": 2, "cap": 2,
             "data_source": "ACTIVITY", "source_spec": {"model": "OutreachActivity", "kind": "sponsored"}},
            {"key": "e10_editor", "label": "Journal/magazine editor/associate/subject/topic/guest editor",
             "field_type": "COUNT_WEIGHT", "order": 15, "weight": 2, "cap": 2,
             "data_source": "ACTIVITY", "source_spec": {"model": "OutreachActivity", "kind": "editor"}},
            {"key": "e11_media", "label": "Radio talk / TV talk",
             "field_type": "COUNT_WEIGHT", "order": 16, "weight": 1, "cap": 2,
             "data_source": "ACTIVITY", "source_spec": {"model": "OutreachActivity", "kind": "media"}},
            {"key": "e12_reviews", "label": "M.Phil/PhD thesis review (other univ.), project reviews, journal peer review",
             "field_type": "COUNT_WEIGHT", "order": 17, "weight": 1, "cap": 1, "requires_evidence": True,
             "data_source": "ACTIVITY", "source_spec": {"model": "OutreachActivity", "kind": "review", "require_record_evidence": True}},
            {"key": "e13_linkage_intl", "label": "International linkages (MoU/LOI approved at UAF) / adjunct faculty",
             "field_type": "COUNT_WEIGHT", "order": 18, "weight": 1, "cap": 1,
             "data_source": "ACTIVITY", "source_spec": {"model": "IndustryLinkage", "international": True}},
            {"key": "e14_linkage_natl", "label": "National/industry linkages (MoU/LOI approved)",
             "field_type": "COUNT_WEIGHT", "order": 19, "weight": 0.5, "cap": 1,
             "data_source": "ACTIVITY", "source_spec": {"model": "IndustryLinkage", "international": False}},
        ],
    },
    {
        "key": "F",
        "title": "Services to University (Administrative)",
        "order": 6,
        "max_marks": 10,
        "parameters": [
            {"key": "f1_dean", "label": "Dean of faculty / assisting VC as Dean",
             "field_type": "COUNT_WEIGHT", "order": 1, "weight": 8,
             "data_source": "ACTIVITY", "source_spec": {"model": "AuthorityAssignment", "post_kind": "DEAN"}},
            {"key": "f1_director", "label": "Director Institutes / Chairperson / Directors ORIC-QEC-Academics / Principal constituent & community colleges",
             "field_type": "COUNT_WEIGHT", "order": 2, "weight": 6,
             "data_source": "ACTIVITY", "source_spec": {"model": "AuthorityAssignment", "post_kind": ["HOD", "PRINCIPAL", "ORIC_HEAD"]}},
            {"key": "f1_incharge", "label": "In-charge of Institute or Department, Additional Director",
             "field_type": "COUNT_WEIGHT", "order": 3, "weight": 4,
             "data_source": "ACTIVITY", "source_spec": {"model": "AuthorityAssignment", "post_kind": "INCHARGE"}},
            {"key": "f2_principal_officer", "label": "Non-academic ≥7 mo: Principal officers, Chief/Hall Warden, DSA, Senior Tutor, Director",
             "field_type": "COUNT_WEIGHT", "order": 4, "weight": 6, "cap": 8,
             "data_source": "ACTIVITY", "source_spec": {"model": "AdminAssignment", "tier": 6, "min_months": 7}},
            {"key": "f2_deputy", "label": "Non-academic ≥7 mo: Deputy/Assoc Wardens, Addl Director, Ethics/Unfair-Means chairs, Assoc DSA/Tutor, radio station head",
             "field_type": "COUNT_WEIGHT", "order": 5, "weight": 4, "cap": 8,
             "data_source": "ACTIVITY", "source_spec": {"model": "AdminAssignment", "tier": 4, "min_months": 7}},
            {"key": "f2_society", "label": "Non-academic ≥7 mo: In-charge society/club, Tutor, Hostel Superintendent",
             "field_type": "COUNT_WEIGHT", "order": 6, "weight": 3, "cap": 8,
             "data_source": "ACTIVITY", "source_spec": {"model": "AdminAssignment", "tier": 3, "min_months": 7}},
            {"key": "f2_coadvisor", "label": "Non-academic ≥7 mo: Co-advisors/co-tutors/Asst Superintendent",
             "field_type": "COUNT_WEIGHT", "order": 7, "weight": 2, "cap": 8,
             "data_source": "ACTIVITY", "source_spec": {"model": "AdminAssignment", "tier": 2, "min_months": 7}},
            {"key": "f3_dept_assignment", "label": "Dean/Director/Chairman assignment ≥8 mo (semester basis) — Area/Farm In-charge, Synopsis Convener, Store In-charge, Secretary BOS/Faculty Board, Exam Coordinator, OBE Convener/Member",
             "field_type": "COUNT_WEIGHT", "order": 8, "weight": 2, "cap": 4,
             "data_source": "ACTIVITY", "source_spec": {"model": "AdminAssignment", "tier": 2, "dept_level": True, "min_months": 8}},
            {"key": "f4_short_term", "label": "Other short-term assignments notified by competent authority",
             "field_type": "COUNT_WEIGHT", "order": 9, "weight": 1, "cap": 4,
             "data_source": "ACTIVITY", "source_spec": {"model": "AdminAssignment", "tier": 1}},
        ],
    },
    {
        "key": "G",
        "title": "Pen Picture",
        "order": 7,
        "max_marks": 10,
        "parameters": [
            {"key": "g1_chair", "label": "G1 — Chairperson marks (of 5; 2 where constituent split applies)",
             "field_type": "NUMBER", "order": 1, "weight": 0, "cap": 5,
             "data_source": "AUTHORITY", "verifier_role": "HOD",
             "rule": {"pen_picture": True, "stage": "G1"}},
            {"key": "g1_principal", "label": "G1 — Principal marks (constituent college/sub-campus, of 3)",
             "field_type": "NUMBER", "order": 2, "weight": 0, "cap": 3,
             "data_source": "AUTHORITY", "verifier_role": "PRINCIPAL",
             "rule": {"pen_picture": True, "stage": "G1", "constituent_only": True}},
            {"key": "g2_dean", "label": "G2 — Dean marks (of 3)",
             "field_type": "NUMBER", "order": 3, "weight": 0, "cap": 3,
             "data_source": "AUTHORITY", "verifier_role": "DEAN",
             "rule": {"pen_picture": True, "stage": "G2"}},
            {"key": "g3_vc", "label": "G3 — Vice-Chancellor marks (of 2)",
             "field_type": "NUMBER", "order": 4, "weight": 0, "cap": 2,
             "data_source": "AUTHORITY", "verifier_role": "VC",
             "rule": {"pen_picture": True, "stage": "G3"}},
        ],
    },
]

# Overall assessment bands — Associate/Professor cells are merged in the source;
# ⚠ assumed values flagged in plan §9.10 — confirm against the original proforma.
GRADE_BANDS = [
    {"designations": ["LECTURER", "ASST_PROF"], "label": "Unsatisfactory", "min": 0, "max": 40},
    {"designations": ["LECTURER", "ASST_PROF"], "label": "Fair", "min": 41, "max": 49},
    {"designations": ["LECTURER", "ASST_PROF"], "label": "Satisfactory", "min": 50, "max": 69},
    {"designations": ["LECTURER", "ASST_PROF"], "label": "Good", "min": 70, "max": 79},
    {"designations": ["LECTURER", "ASST_PROF"], "label": "Excellent", "min": 80, "max": 89},
    {"designations": ["LECTURER", "ASST_PROF"], "label": "Outstanding", "min": 90, "max": 100},
    {"designations": ["ASSOC_PROF", "PROFESSOR"], "label": "Unsatisfactory", "min": 0, "max": 40},   # ⚠ assumed
    {"designations": ["ASSOC_PROF", "PROFESSOR"], "label": "Fair", "min": 41, "max": 59},
    {"designations": ["ASSOC_PROF", "PROFESSOR"], "label": "Satisfactory", "min": 60, "max": 69},
    {"designations": ["ASSOC_PROF", "PROFESSOR"], "label": "Good", "min": 70, "max": 79},          # ⚠ assumed
    {"designations": ["ASSOC_PROF", "PROFESSOR"], "label": "Excellent", "min": 80, "max": 94},
    {"designations": ["ASSOC_PROF", "PROFESSOR"], "label": "Outstanding", "min": 95, "max": 100},
]

# One-increment thresholds; appreciation & extra-increment thresholds per proforma.
INCREMENT_RULES = [
    # BPS
    {"type": "BPS_REGULAR", "desig": "LECTURER",  "increment": 50, "appreciation": 80, "extra": 90},
    {"type": "BPS_PROBATION", "desig": "LECTURER", "increment": 50, "appreciation": 80, "extra": 90},
    {"type": "BPS_REGULAR", "desig": "ASST_PROF",  "increment": 55, "appreciation": 80, "extra": 90},
    {"type": "BPS_PROBATION", "desig": "ASST_PROF", "increment": 55, "appreciation": 80, "extra": 90},
    {"type": "BPS_REGULAR", "desig": "ASSOC_PROF", "increment": 60, "appreciation": 80, "extra": 90},
    {"type": "TENURED",     "desig": "ASSOC_PROF", "increment": 60, "appreciation": 80, "extra": 90},
    {"type": "BPS_REGULAR", "desig": "PROFESSOR",  "increment": 65, "appreciation": 80, "extra": 90},
    {"type": "TENURED",     "desig": "PROFESSOR",  "increment": 65, "appreciation": 80, "extra": 90},
    # TTS — Asst Prof year 1–2 at 60, then 70
    {"type": "TTS", "desig": "ASST_PROF",  "year_min": 1, "year_max": 2, "increment": 60, "appreciation": 85, "extra": 95},
    {"type": "TTS", "desig": "ASST_PROF",  "year_min": 3, "increment": 70, "appreciation": 85, "extra": 95},
    {"type": "TTS", "desig": "ASSOC_PROF", "increment": 75, "appreciation": 85, "extra": 95},
    {"type": "TTS", "desig": "PROFESSOR",  "increment": 80, "appreciation": 85, "extra": 95},
]

PEN_PICTURE_GRADES = [
    ("Outstanding", 9, 10), ("Excellent", 7, 8), ("Good", 5, 6),
    ("Satisfactory with remarks", 4, 4), ("Unsatisfactory/Warning", 1, 3),
]

# Category narration — condensed from the official 7-page proforma so users
# know what each section asks for (rendered on the /sar accordions).
SECTION_HELP = {
    "A": ("Teaching (A1, max 25) + supervision (A2, max 15). A1: credit-hours "
          "ratio × 18 (1.5 cr per 3-contact-hr practical, joint-teach only); "
          "LMS/OBE course-file items are awarded by the HoD with the OBE "
          "Committee; student-evaluation/QEC max 2. A2: PhD produced 4/3/1 "
          "(sup/co-sup/member), ongoing post-comprehensive 2/1/0.5 (member "
          "≤3), MS produced 2 or 2.5 with ISSN article /1/0.5 (member ≤3), "
          "seminar ≤2, FYP ≤5 (≤10 if under 4 MS students). ISSN-article "
          "claims can't re-claim in D. Proportionate A1/A2 for TTS year 1–2."),
    "B": ("Funding × marks/million — PI 1, Co-PI 0.25 (max 5); ORIC-screened "
          "submissions 0.5/project (max 4); UAF consultancy ≥0.5 M → 2; "
          "industry MoU → 1; international award 5, national award 4 (max 4). "
          "Earned/ongoing/completed grants within the year; no "
          "double-counting; dev projects need an R&D component."),
    "C": ("Marks to the main filer/PI. BIC/NIC lead startup 3 / co-lead 2 / "
          "supervised student-led startup 2 (min turnover 0.25 M); certified "
          "patent/variety/breed/technology/trademark/whole-genome 7; "
          "submitted patent (ORIC-verified) 1 (max 2); NCBI accession 1 "
          "(max 4); policy brief 1 (max 4)."),
    "D": ("Impact factor ≥4: lead/corresponding 6, co-author 3 · IF 2–<4: "
          "4 / 2 · IF <2: 2 / 1 (max 4) · HEC-recognized no-IF: 0.5 / 0.25 "
          "(max 3) · popular/editorial 0.5 / 0.25 (max 2) · abstracts 0.25 "
          "(max 1) · book 3 foreign / 1.5 local (max 3) · book chapter 1 "
          "(max 3)."),
    "E": ("On-farm demo full cycle 4/activity (report essential) · 2-day "
          "event organizer intl 4 / natl 2, member 2 / 1 · 1-day organizer "
          "2 / 1, member 1 / 0.5 (max 2 activities) · oral/poster/keynote "
          "foreign 2 / local 1 (max 4) · webinar 0.25 (max 2) · trainings/"
          "field day 1 (max 2) · sponsored events 2 (max 2) · journal "
          "editor 2 (max 2) · radio/TV 1 (max 2) · reviews 1 (max 1) · "
          "linkages intl 1 / natl 0.5 (max 1). Intl = foreign speakers "
          "(2 for 1-day, 3 for 2-day); natl ≥3 outside-UAF speakers."),
    "F": ("Marks verified by the office that assigned the duty. Dean/"
          "asst-VC 8 · Director/Chair/ORIC/QEC/Principal 6 · in-charge/"
          "addl director 4 · statutory non-academic ≥7 months (max 8): "
          "officers/warden/DSA 6, deputies/ethics chairs 4, society/"
          "tutor/superintendent 3, co-advisors 2 · Dean-assigned ≥8 months "
          "2/assignment (max 4) · short-term notified assignments 1 (max 4)."),
    "G": ("Confidential — written by authorities, never visible to the "
          "subject. G1 HoD 5 (constituent colleges: Chair 2 + Principal 3) · "
          "G2 Dean 3 · G3 VC 2. Professors: VC writes all of G; if the HoD "
          "is an Assoc Prof, Dean writes G1+G2 for Assoc Profs. 'Good' (≥5) "
          "is mandatory for increment. Outstanding 9–10 · Excellent 7–8 · "
          "Good 5–6 · Satisfactory 4 · Unsatisfactory 1–3."),
}

# Sub-section bands — the paper's lettered/numbered parts inside each category.
SECTION_GROUPS = {
    "A": {
        "A1": {"title": "Teaching", "max": "25",
               "help": ("Credit-hours ratio × 18 — practicals: 1.5 cr per "
                        "3-contact-hour session (joint-teach only). Course-file/"
                        "LMS/OBE items are awarded by the HoD with the "
                        "Departmental OBE Committee; student-evaluation/QEC "
                        "max 2.")},
        "A2": {"title": "Student Supervision", "max": "15",
               "help": ("PhD produced 4/3/1 · ongoing post-comprehensive "
                        "2/1/0.5 (member ≤3) · MS produced 2 or 2.5 with ISSN "
                        "article /1/0.5 (member ≤3) · seminar ≤2 · FYP ≤5 "
                        "(≤10 if under 4 MS students). ISSN-article claims "
                        "can't re-claim in D.")},
    },
    "F": {
        "F1": {"title": "Academic administrative assignments",
               "help": ("Dean/asst-VC 8 · Director/Chairperson/ORIC/QEC/"
                        "Academics/Principals 6 · in-charge/additional "
                        "director 4 — counted from verified post records.")},
        "F2": {"title": "Statutory non-academic assignments — min 7 months",
               "max": "8",
               "help": ("Principal officers, Chief/Hall Warden, DSA, Senior "
                        "Tutor, Director 6 · deputy/assoc wardens, ethics/"
                        "unfair-means chairs, assoc DSA/tutor, station head "
                        "4 · society/club in-charge, tutor, hostel "
                        "superintendent 3 · co-advisors/co-tutors/asst "
                        "superintendent 2.")},
        "F3": {"title": "Dean/Director/Chairman assignments — ≥8 months, semester basis",
               "max": "4",
               "help": ("2 marks per assignment — Area/Farm in-charge, "
                        "Synopsis Scrutiny convener, permanent store "
                        "in-charge, Secretary BOS/Faculty Board, exam "
                        "coordinator, OBE convener/member…")},
        "F4": {"title": "Other short-term notified assignments", "max": "4",
               "help": ("1 mark each — notified by competent authority / "
                        "Dean / Director / Chairman / Principal.")},
    },
    "G": {
        "G1": {"title": "HoD", "max": "5",
               "help": ("Professionalism, integrity, leadership, discipline, "
                        "teamwork, workplace ethics & conduct. Constituent "
                        "colleges: Chairperson 2 + Principal 3.")},
        "G2": {"title": "Dean", "max": "3",
               "help": "Same parameters as G1 — awarded by the Dean."},
        "G3": {"title": "Vice-Chancellor", "max": "2",
               "help": "Same parameters — awarded by the Vice-Chancellor."},
    },
}

# Which sub-section band each parameter belongs to (A already carries inline
# "group" on its params — these fill in the rest).
PARAM_GROUPS = {
    "f1_dean": "F1", "f1_director": "F1", "f1_incharge": "F1",
    "f2_principal_officer": "F2", "f2_deputy": "F2",
    "f2_society": "F2", "f2_coadvisor": "F2",
    "f3_dept_assignment": "F3", "f4_short_term": "F4",
    "g1_chair": "G1", "g1_principal": "G1",
    "g2_dean": "G2", "g3_vc": "G3",
}

# Per-row footnotes — the conditions the paper prints next to each item.
PARAM_NOTES = {
    "a2_phd_prod_mem": "max 3 marks",
    "a2_phd_on_mem": "max 3 marks",
    "a2_ms_prod_mem": "max 3 marks",
    "a2_ms_prod_sup_pub": "ISSN article required — cannot re-claim in D",
    "a2_seminar": "max 2 marks",
    "a2_fyp": "≤5 marks; becomes ≤10 if fewer than 4 MS students supervised",
    "b3_oric_screened": "PI only · max 4 projects",
    "c4_certified_ip": "marks to the main filer/PI",
    "c5_submitted_ip": "ORIC-verified · max 2",
    "c6_ncbi": "max 4",
    "c7_policy_brief": "verified by Center for Agri. Policy, Law & Governance · max 4",
    "d3_if2_lead": "max 4",
    "d3_if2_co": "max 4",
    "d4_nonif_lead": "max 3",
    "d4_nonif_co": "max 3",
    "d5_popular_lead": "max 2",
    "d5_popular_co": "max 2",
    "d6_abstracts": "max 1",
    "d7_book_foreign": "foreign publisher · max 3",
    "d7_book_local": "local publisher · max 3",
    "d8_chapters": "max 3",
    "e1_farm": "report essential — through ORIC or TT Unit",
    "e2_conf2_org_intl": "max 2 activities · intl = ≥3 foreign speakers",
    "e2_conf2_org_natl": "max 2 activities · natl = ≥3 outside-UAF speakers",
    "e3_conf2_mem_intl": "max 2 activities · intl = ≥3 foreign speakers",
    "e3_conf2_mem_natl": "max 2 activities · natl = ≥3 outside-UAF speakers",
    "e4_conf1_org_intl": "max 2 activities · intl = ≥2 foreign speakers",
    "e4_conf1_org_natl": "max 2 activities · natl = ≥3 outside-UAF speakers",
    "e5_conf1_mem_intl": "max 2 activities · intl = ≥2 foreign speakers",
    "e5_conf1_mem_natl": "max 2 activities · natl = ≥3 outside-UAF speakers",
    "e6_presentation_foreign": "max 4",
    "e6_presentation_local": "max 4",
    "e7_webinar": "max 2",
    "e8_trainings": "university-approved only · max 2",
    "e9_sponsored": "max 2",
    "e10_editor": "max 2",
    "e11_media": "max 2",
    "e12_reviews": "evidence essential · max 1",
    "e13_linkage_intl": "UAF-approved MoU/LOI · max 1",
    "e14_linkage_natl": "UAF-approved MoU/LOI · max 1",
}
