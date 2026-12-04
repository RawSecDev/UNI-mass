"""Official SAR dossier — WeasyPrint PDF + tamper-evident snapshot."""
import hashlib
import json
from decimal import Decimal

from django.db import models
from django.template.loader import render_to_string
from django.utils import timezone

from .engine import current_designation_year, resolve_outcome, score_sar
from .models import SARSnapshot


def dossier_context(sar):
    """Everything the proforma PDF needs: header fields, sections, scores, actions."""
    emp = sar.employee
    breakdown = score_sar(sar)
    pen_total = sar.pen_pictures.aggregate(t=models.Sum("marks"))["t"]
    outcome = resolve_outcome(sar, Decimal(str(breakdown["grand"])), pen_total)

    values = {str(v.parameter_id): v for v in sar.values.select_related("parameter", "parameter__section")}
    sections = []
    for sec in sar.cycle.template.sections.prefetch_related("parameters").order_by("order"):
        rows = []
        for p in sec.parameters.order_by("order"):
            v = values.get(str(p.id))
            rows.append({
                "param": p, "value": v,
                "claimed": breakdown["params"].get(p.key, {}).get("claimed"),
                "verified": breakdown["params"].get(p.key, {}).get("verified"),
                "evidence": [
                    {"name": l.file.original_name, "sha256": l.file.versions.order_by("-created_at").values_list("sha256", flat=True).first()}
                    for l in (v.links.all() if v else [])
                ] if v else [],
            })
        sections.append({
            "key": sec.key, "title": sec.title,
            "max": breakdown["sections"].get(sec.key, {}).get("max"),
            "claimed": breakdown["sections"].get(sec.key, {}).get("claimed"),
            "rows": rows,
        })

    actions = []
    if sar.workflow_instance_id:
        for t in sar.workflow_instance.tasks.select_related("stage").order_by("created_at"):
            for a in t.actions.select_related("actor").order_by("created_at"):
                actions.append({
                    "stage": t.stage.label, "actor": str(a.actor), "action": a.action,
                    "comment": a.comment, "at": a.created_at, "hash": a.signature_hash[:12],
                })

    return {
        "sar": sar, "emp": emp, "cycle": sar.cycle,
        "sections": sections, "grand": breakdown["grand"],
        "pens": sar.pen_pictures.select_related("author"),
        "pen_total": pen_total, "outcome": outcome, "actions": actions,
        "generated_at": timezone.now(),
        "verified_grand": sar.total_verified,
        "year_in_current_designation": current_designation_year(
            emp, as_of=sar.cycle.period_to),
    }


def render_dossier_html(sar):
    return render_to_string("sar/dossier.html", dossier_context(sar))


def generate_dossier_pdf(sar):
    from weasyprint import HTML
    html = render_dossier_html(sar)
    return HTML(string=html).write_pdf()


def snapshot_data(sar):
    """JSON-serializable frozen record — values, scores, hashes, actions."""
    ctx = dossier_context(sar)
    return {
        "sar_id": str(sar.pk),
        "employee": {"p_no": sar.employee.p_no, "name": sar.employee.full_name,
                     "designation": sar.employee.designation},
        "cycle": sar.cycle.name,
        "template_version": sar.cycle.template.version,
        "status": sar.status,
        "total_claimed": float(sar.total_claimed or 0),
        "total_verified": float(sar.total_verified or 0),
        "pen_total": float(ctx["pen_total"] or 0),
        "outcome": ctx["outcome"],
        "sections": [
            {"key": s["key"], "claimed": s["claimed"], "max": s["max"],
             "rows": [{"key": r["param"].key, "claimed": r["claimed"], "verified": r["verified"],
                       "evidence": r["evidence"]} for r in s["rows"]]}
            for s in ctx["sections"]
        ],
        "actions": [
            {**a, "at": a["at"].isoformat() if a["at"] else None}
            for a in ctx["actions"]
        ],
        "snapshotted_at": timezone.now().isoformat(),
    }


def snapshot_sar(sar, locked_by=None):
    """Freeze the SAR: JSON snapshot + SHA-256 + optional PDF attachment."""
    data = snapshot_data(sar)
    sha = hashlib.sha256(json.dumps(data, sort_keys=True, default=str).encode()).hexdigest()
    snap = SARSnapshot.objects.create(sar=sar, data=data, sha256=sha, locked_by=locked_by)
    return snap
