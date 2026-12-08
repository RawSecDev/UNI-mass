"""Official University of Agriculture Faisalabad academic organisation.

The structure is seeded as configuration data, not hard-coded into workflow logic.
It is based on UAF's public 2025-26 prospectus, ORIC Quick Facts (Feb 2026), and
the faculty/department pages on uaf.edu.pk. Institutes and centres are first-class
organisation units; institute sections/disciplines are child units where UAF
publicly identifies them as distinct academic sections.
"""

from apps.org.models import Campus, Faculty, OrgUnit, OrgUnitKind, Post, PostKind


FACULTIES = [
    {
        "code": "AGRI",
        "name": "Faculty of Agriculture",
        "units": [
            ("AGRONOMY", "Department of Agronomy", OrgUnitKind.DEPARTMENT, []),
            ("PBG", "Department of Plant Breeding & Genetics", OrgUnitKind.DEPARTMENT, []),
            ("ENTOMOLOGY", "Department of Entomology", OrgUnitKind.DEPARTMENT, []),
            ("PLANT-PATH", "Department of Plant Pathology", OrgUnitKind.DEPARTMENT, []),
            ("FRM", "Department of Forestry & Range Management", OrgUnitKind.DEPARTMENT, []),
            ("IHS", "Institute of Horticultural Sciences", OrgUnitKind.INSTITUTE, [
                ("IHS-FRUIT", "Fruit Sciences Section", OrgUnitKind.DEPARTMENT),
                ("IHS-VEG", "Vegetable Sciences Section", OrgUnitKind.DEPARTMENT),
                ("IHS-FLOR", "Floriculture & Landscape Section", OrgUnitKind.DEPARTMENT),
                ("IHS-POSTHARVEST", "Postharvest Technology Section", OrgUnitKind.DEPARTMENT),
                ("IHS-TISSUE", "Plant Tissue Culture Section", OrgUnitKind.DEPARTMENT),
                ("IHS-MUSHROOM", "Mushroom Culture Section", OrgUnitKind.DEPARTMENT),
                ("IHS-SEED", "Seed Production Section", OrgUnitKind.DEPARTMENT),
                ("IHS-MEDPLANT", "Medicinal Plants Production Section", OrgUnitKind.DEPARTMENT),
            ]),
            ("ISES", "Institute of Soil & Environmental Sciences", OrgUnitKind.INSTITUTE, [
                ("ISES-SOIL", "Soil Science Section", OrgUnitKind.DEPARTMENT),
                ("ISES-ENV", "Environmental Sciences Section", OrgUnitKind.DEPARTMENT),
            ]),
            ("CABB", "Centre of Agricultural Biochemistry & Biotechnology", OrgUnitKind.CENTRE, []),
        ],
    },
    {
        "code": "SOCSCI",
        "name": "Faculty of Social Sciences",
        "units": [
            ("RURAL-SOC", "Department of Rural Sociology", OrgUnitKind.DEPARTMENT, []),
            ("CONT-EDU", "Department of Continuing Education", OrgUnitKind.DEPARTMENT, []),
            ("IBMS", "Institute of Business Management Sciences", OrgUnitKind.INSTITUTE, []),
            ("IAEERD", "Institute of Agricultural Extension, Education & Rural Development", OrgUnitKind.INSTITUTE, []),
            ("IARE", "Institute of Agricultural & Resource Economics", OrgUnitKind.INSTITUTE, []),
            ("PTSDC", "Professional Training & Skill Development Centre", OrgUnitKind.CENTRE, []),
        ],
    },
    {
        "code": "AGRI-ENG",
        "name": "Faculty of Agricultural Engineering & Technology",
        "units": [
            ("FMP", "Department of Farm Machinery & Power", OrgUnitKind.DEPARTMENT, []),
            ("FTT", "Department of Fibre & Textile Technology", OrgUnitKind.DEPARTMENT, []),
            ("IRRIGATION", "Department of Irrigation & Drainage", OrgUnitKind.DEPARTMENT, []),
            ("SEE", "Department of Structures & Environmental Engineering", OrgUnitKind.DEPARTMENT, []),
            ("ESE", "Department of Energy Systems Engineering", OrgUnitKind.DEPARTMENT, []),
            ("FOOD-ENG", "Department of Food Engineering", OrgUnitKind.DEPARTMENT, []),
        ],
    },
    {
        "code": "VET",
        "name": "Faculty of Veterinary Science",
        "units": [
            ("ANATOMY", "Department of Anatomy", OrgUnitKind.DEPARTMENT, []),
            ("PATHOLOGY", "Department of Pathology", OrgUnitKind.DEPARTMENT, []),
            ("CMS", "Department of Clinical Medicine & Surgery", OrgUnitKind.DEPARTMENT, []),
            ("THERIO", "Department of Theriogenology", OrgUnitKind.DEPARTMENT, []),
            ("PARASITOL", "Department of Parasitology", OrgUnitKind.DEPARTMENT, []),
            ("IMICRO", "Institute of Microbiology", OrgUnitKind.INSTITUTE, [
                ("IMICRO-BACT", "Bacteriology Section", OrgUnitKind.DEPARTMENT),
                ("IMICRO-MYCOL", "Mycology Section", OrgUnitKind.DEPARTMENT),
                ("IMICRO-VIR", "Virology Section", OrgUnitKind.DEPARTMENT),
                ("IMICRO-IMMUNO", "Immunology Section", OrgUnitKind.DEPARTMENT),
                ("IMICRO-VACC", "Vaccinology Section", OrgUnitKind.DEPARTMENT),
                ("IMICRO-BIOTECH", "Biotechnology Section", OrgUnitKind.DEPARTMENT),
                ("IMICRO-EPH", "Microbial Epidemiology & Public Health Section", OrgUnitKind.DEPARTMENT),
            ]),
            ("IPP", "Institute of Physiology & Pharmacology", OrgUnitKind.INSTITUTE, []),
        ],
    },
    {
        "code": "ANIM-HUSB",
        "name": "Faculty of Animal Husbandry",
        "units": [
            ("IADS", "Institute of Animal & Dairy Sciences", OrgUnitKind.INSTITUTE, [
                ("IADS-ABG", "Animal Breeding & Genetics Section", OrgUnitKind.DEPARTMENT),
                ("IADS-LM", "Livestock Management Section", OrgUnitKind.DEPARTMENT),
                ("IADS-NUTR", "Animal Nutrition Section", OrgUnitKind.DEPARTMENT),
                ("IADS-POULTRY", "Poultry Science Section", OrgUnitKind.DEPARTMENT),
            ]),
        ],
    },
    {
        "code": "SCI",
        "name": "Faculty of Sciences",
        "units": [
            ("BOTANY", "Department of Botany", OrgUnitKind.DEPARTMENT, []),
            ("CS", "Department of Computer Science", OrgUnitKind.DEPARTMENT, []),
            ("CHEMISTRY", "Department of Chemistry", OrgUnitKind.DEPARTMENT, []),
            ("BIOCHEM", "Department of Biochemistry", OrgUnitKind.DEPARTMENT, []),
            ("PHYSICS", "Department of Physics", OrgUnitKind.DEPARTMENT, []),
            ("MATH-STAT", "Department of Mathematics & Statistics", OrgUnitKind.DEPARTMENT, []),
            ("ZWF", "Department of Zoology, Wildlife & Fisheries", OrgUnitKind.DEPARTMENT, []),
        ],
    },
    {
        "code": "ARTS-HUM",
        "name": "Faculty of Arts & Humanities",
        "units": [
            ("ENG-LING", "Department of English & Linguistics", OrgUnitKind.DEPARTMENT, []),
            ("ISLAMIC-ST", "Department of Islamic Studies", OrgUnitKind.DEPARTMENT, []),
            ("WARIS-SHAH", "Waris Shah Chair", OrgUnitKind.CENTRE, []),
            ("PAK-STUDIES", "Department of Pakistan Studies, History, Anthropology & Psychology", OrgUnitKind.DEPARTMENT, []),
            ("ARTS-DESIGN", "Department of Arts & Design", OrgUnitKind.DEPARTMENT, []),
        ],
    },
    {
        "code": "FOOD-NUTR",
        "name": "Faculty of Food, Nutrition & Home Sciences",
        "units": [
            ("NIFSAT", "National Institute of Food Science & Technology", OrgUnitKind.INSTITUTE, [
                ("NIFSAT-NFS", "Nutrition & Food Safety Section", OrgUnitKind.DEPARTMENT),
                ("NIFSAT-GRAIN", "Grain Science & Technology Section", OrgUnitKind.DEPARTMENT),
                ("NIFSAT-DAIRY-MEAT", "Dairy & Meat Technology Section", OrgUnitKind.DEPARTMENT),
                ("NIFSAT-FV", "Fruits & Vegetables Technology Section", OrgUnitKind.DEPARTMENT),
                ("NIFSAT-OIL-SUGAR", "Oil & Sugar Technology Section", OrgUnitKind.DEPARTMENT),
                ("NIFSAT-FMB", "Food Microbiology & Biotechnology Section", OrgUnitKind.DEPARTMENT),
                ("FTTC", "Food Technology Transfer Centre", OrgUnitKind.CENTRE),
            ]),
            ("IHOME", "Institute of Home Sciences", OrgUnitKind.INSTITUTE, [
                ("IHOME-FN", "Food & Nutrition Section", OrgUnitKind.DEPARTMENT),
                ("IHOME-TEXTILE", "Textile & Clothing Section", OrgUnitKind.DEPARTMENT),
                ("IHOME-HDFS", "Human Development & Family Studies Section", OrgUnitKind.DEPARTMENT),
                ("IHOME-ART", "Art & Design Section", OrgUnitKind.DEPARTMENT),
                ("IHOME-INTERIOR", "Interior & Environmental Design Section", OrgUnitKind.DEPARTMENT),
                ("IHOME-RFM", "Resource & Facility Management Section", OrgUnitKind.DEPARTMENT),
            ]),
        ],
    },
    {
        "code": "HEALTH-PHARM",
        "name": "Faculty of Health & Pharmaceutical Sciences",
        "units": [
            ("PHARMACY", "Department of Pharmacy", OrgUnitKind.DEPARTMENT, []),
            ("EPH", "Department of Epidemiology & Public Health", OrgUnitKind.DEPARTMENT, []),
            ("MPN", "Department of Medicinal Plants & Nutraceuticals", OrgUnitKind.DEPARTMENT, []),
            ("NBSRTRC", "Neurocognitive Behavioural Sciences Research, Treatment & Rehabilitation Centre", OrgUnitKind.CENTRE, []),
            ("MHC", "Medical & Health Centre", OrgUnitKind.CENTRE, []),
        ],
    },
]

UNIVERSITY_UNITS = [
    ("PBI", "Punjab Bio-energy Institute", OrgUnitKind.INSTITUTE),
    ("CONFUCIUS", "Confucius Institute", OrgUnitKind.INSTITUTE),
    ("CAS-AFS", "Centre for Advanced Studies in Agriculture & Food Security", OrgUnitKind.CENTRE),
    ("PKNC", "Pak-Korea Nutrition Centre", OrgUnitKind.CENTRE),
    ("WMRC", "Water Management Research Centre", OrgUnitKind.CENTRE),
    ("BIC", "Business Incubation Centre", OrgUnitKind.CENTRE),
    ("ORIC", "Office of Research, Innovation & Commercialization", OrgUnitKind.OFFICE),
    ("REGISTRAR-OFFICE", "Office of the Registrar", OrgUnitKind.OFFICE),
    ("TREASURER-OFFICE", "Office of the Treasurer", OrgUnitKind.OFFICE),
    ("CONTROLLER-EXAM", "Office of the Controller of Examinations", OrgUnitKind.OFFICE),
    ("QEC", "Directorate of Quality Enhancement", OrgUnitKind.OFFICE),
    ("DGS", "Directorate of Graduate Studies", OrgUnitKind.OFFICE),
    ("DATRC", "Directorate of Academics & Teaching Resource Center", OrgUnitKind.OFFICE),
    ("EXT-LINK", "Directorate of External Linkages", OrgUnitKind.OFFICE),
    ("STUDENT-AFFAIRS", "Directorate of Students' Affairs", OrgUnitKind.OFFICE),
    ("ITRCDB", "Directorate of IT Resource Center & Data Bank", OrgUnitKind.OFFICE),
    ("HR-DIR", "Directorate of Human Resource", OrgUnitKind.OFFICE),
    ("DFAUA", "Directorate of Financial Assistance & University Advancement", OrgUnitKind.OFFICE),
    ("PLANNING-DEV", "Directorate of Planning & Development", OrgUnitKind.OFFICE),
    ("DPIC", "Directorate of Procurement & Inventory Control", OrgUnitKind.OFFICE),
    ("ADMISSIONS", "Directorate of Admission & Strategic Planning", OrgUnitKind.OFFICE),
    ("SPORTS", "Directorate of Sports", OrgUnitKind.OFFICE),
    ("PUBLIC-REL", "Directorate of Public Relations", OrgUnitKind.OFFICE),
    ("PUBLICATIONS", "Directorate of Publications", OrgUnitKind.OFFICE),
    ("MONITORING-EVAL", "Directorate of Monitoring & Evaluation", OrgUnitKind.OFFICE),
    ("FARMS", "Directorate of Farms", OrgUnitKind.OFFICE),
    ("OUTREACH", "Directorate of Outreach", OrgUnitKind.OFFICE),
]

ORIC_WINGS = [
    ("ORIC-RDO", "Research Development & Operations Wing"),
    ("ORIC-INNOVATION", "Innovation Wing"),
    ("ORIC-COMMERCIALIZATION", "Research Commercialization & Entrepreneurship Wing"),
]

CONSTITUENT_COLLEGES = [
    ("TTS-COLLEGE", "Constituent College Toba Tek Singh / PARS"),
    ("BUREWALA-COL", "Constituent College Burewala-Vehari"),
    ("DEPALPUR-COL", "Constituent College Depalpur-Okara"),
    ("COMMUNITY-COL", "UAF Community College"),
]

CAMPUSES = [
    ("MAIN", "Main Campus — Faisalabad", True),
    ("TTS", "Toba Tek Singh Campus", False),
    ("BUREWALA", "Burewala-Vehari Campus", False),
    ("DEPALPUR", "Depalpur-Okara Campus", False),
]


def _upsert(model, lookup, defaults):
    obj = model.objects.filter(**lookup).first()
    if obj is None:
        return model.objects.create(**lookup, **defaults), True
    changed = []
    for key, value in defaults.items():
        if getattr(obj, key) != value:
            setattr(obj, key, value)
            changed.append(key)
    if changed:
        obj.save(update_fields=changed)
    return obj, False


def _ensure_post(kind, org_unit, title):
    post = Post.objects.filter(kind=kind, org_unit=org_unit).first()
    if post is None:
        Post.objects.create(kind=kind, org_unit=org_unit, title=title[:150])
    elif post.title != title[:150]:
        post.title = title[:150]
        post.save(update_fields=["title"])


def seed_uaf_hierarchy():
    """Create/update the UAF hierarchy inside the current tenant context.

    Existing acceptance data used a fabricated "Faculty of Computing". UAF does
    not have that faculty; Computer Science belongs to the Faculty of Sciences.
    To preserve workflow object identities, that legacy faculty/office is renamed
    rather than deleted, so existing dean posts, employee rows and SAR instances
    continue to resolve correctly.
    """
    campuses = {}
    for code, name, is_main in CAMPUSES:
        campuses[code], _ = _upsert(Campus, {"code": code}, {"name": name, "is_main": is_main})
    main = campuses["MAIN"]

    legacy_fc = Faculty.objects.filter(code="FC").first()
    existing_sci = Faculty.objects.filter(code="SCI").first()
    if legacy_fc and not existing_sci:
        legacy_fc.code = "SCI"
        legacy_fc.name = "Faculty of Sciences"
        legacy_fc.campus = main
        legacy_fc.save(update_fields=["code", "name", "campus"])

    legacy_dean_office = OrgUnit.objects.filter(code="DEAN-FC").first()
    if legacy_dean_office and not OrgUnit.objects.filter(code="DEAN-SCI").exists():
        legacy_dean_office.code = "DEAN-SCI"
        legacy_dean_office.name = "Dean Office — Faculty of Sciences"
        legacy_dean_office.save(update_fields=["code", "name"])

    faculty_count = unit_count = 0
    for spec in FACULTIES:
        faculty, _ = _upsert(
            Faculty, {"code": spec["code"]},
            {"name": spec["name"], "campus": main},
        )
        faculty_count += 1

        dean_code = f"DEAN-{spec['code']}"
        dean_office, _ = _upsert(OrgUnit, {"code": dean_code}, {
            "name": f"Dean Office — {spec['name']}",
            "kind": OrgUnitKind.OFFICE,
            "faculty": faculty,
            "parent": None,
            "is_constituent": False,
        })
        dean_post = Post.objects.filter(kind=PostKind.DEAN, org_unit__faculty=faculty).first()
        dean_title = f"Dean — {spec['name']}"[:150]
        if dean_post is None:
            Post.objects.create(title=dean_title, kind=PostKind.DEAN, org_unit=dean_office)
        else:
            changed = []
            if dean_post.org_unit_id != dean_office.id:
                dean_post.org_unit = dean_office; changed.append("org_unit")
            if dean_post.title != dean_title:
                dean_post.title = dean_title; changed.append("title")
            if changed:
                dean_post.save(update_fields=changed)

        def add_unit(code, name, kind, parent_faculty, parent=None):
            nonlocal unit_count
            unit, _ = _upsert(OrgUnit, {"code": code}, {
                "name": name,
                "kind": kind,
                "faculty": parent_faculty,
                "parent": parent,
                "is_constituent": False,
            })
            unit_count += 1
            _ensure_post(PostKind.HOD, unit, f"Chairman/Director — {name}")
            return unit

        for code, name, kind, children in spec["units"]:
            unit = add_unit(code, name, kind, faculty)
            for child_code, child_name, child_kind in children:
                add_unit(child_code, child_name, child_kind, faculty, parent=unit)

    for code, name, kind in UNIVERSITY_UNITS:
        unit, _ = _upsert(OrgUnit, {"code": code}, {
            "name": name, "kind": kind, "faculty": None, "parent": None, "is_constituent": False,
        })
        unit_count += 1
        if code == "ORIC":
            oric_title = f"Director ORIC — {name}"[:150]
            Post.objects.filter(kind=PostKind.HOD, org_unit=unit).update(kind=PostKind.ORIC_HEAD, title=oric_title)
            _ensure_post(PostKind.ORIC_HEAD, unit, oric_title)
        else:
            _ensure_post(PostKind.HOD, unit, f"Director/In-charge — {name}")

    oric = OrgUnit.objects.filter(code="ORIC").first()
    if oric:
        for code, name in ORIC_WINGS:
            _upsert(OrgUnit, {"code": code}, {
                "name": name, "kind": OrgUnitKind.OFFICE, "faculty": None,
                "parent": oric, "is_constituent": False,
            })
            unit_count += 1

    for code, name in CONSTITUENT_COLLEGES:
        unit, _ = _upsert(OrgUnit, {"code": code}, {
            "name": name, "kind": OrgUnitKind.COLLEGE, "faculty": None,
            "parent": None, "is_constituent": True,
        })
        unit_count += 1
        _ensure_post(PostKind.PRINCIPAL, unit, f"Principal — {name}")

    return {"faculties": faculty_count, "units": OrgUnit.objects.count()}
