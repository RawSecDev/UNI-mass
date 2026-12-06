"""Config-driven dataset/metric execution. Renderers consume plain tabular rows."""
from django.apps import apps
from django.db.models import Avg, Count, Max, Sum


def model_for(dataset):
    return apps.get_model(dataset.base_model)


def queryset_for(dataset, tenant=None, period=None):
    model = model_for(dataset)
    qs = model.all_objects.all() if hasattr(model, "all_objects") else model.objects.all()
    if tenant is not None and hasattr(model, "tenant"):
        qs = qs.filter(tenant=tenant)
    if dataset.trust == "VERIFIED_ONLY" and hasattr(model, "status"):
        qs = qs.filter(status="VERIFIED")
    elif dataset.trust == "INCLUDE_CLAIMED" and hasattr(model, "status"):
        qs = qs.filter(status__in=("VERIFIED", "CLAIMED"))
    for key, value in (dataset.default_filters or {}).items():
        qs = qs.filter(**{key: value})
    if period is not None:
        if hasattr(model, "period_start") and hasattr(model, "period_end"):
            from django.db.models import Q
            overlap = Q(period_start__lte=period.end_date, period_end__gte=period.start_date)
            if hasattr(model, "year"):
                overlap |= Q(period_start__isnull=True, year__gte=period.start_date.year, year__lte=period.end_date.year)
            qs = qs.filter(overlap)
        elif hasattr(model, "reporting_period"):
            qs = qs.filter(reporting_period=period)
        elif hasattr(model, "year"):
            qs = qs.filter(year__gte=period.start_date.year, year__lte=period.end_date.year)
    return qs


def metric_value(metric, tenant=None, period=None):
    qs = queryset_for(metric.dataset, tenant, period)
    for key, value in (metric.filters or {}).items():
        qs = qs.filter(**{key: value})
    agg = metric.aggregation
    field = metric.field or "pk"
    if agg == "COUNT":
        return qs.count()
    if agg == "DISTINCT":
        return qs.values(field).distinct().count()
    if agg == "SUM":
        return qs.aggregate(v=Sum(field))["v"] or 0
    if agg == "AVG":
        return qs.aggregate(v=Avg(field))["v"] or 0
    if agg == "MAX":
        return qs.aggregate(v=Max(field))["v"] or 0
    raise ValueError(f"Unsupported aggregation {agg}")


def resolve_field(obj, path):
    value = obj
    for part in path.split("."):
        value = getattr(value, part, None)
        if value is None:
            return ""
    return value


def run_template(template, tenant, period=None):
    """Run configured sections into plain tables. Metric columns are scalar; field
    columns iterate the section dataset. This is intentionally small and explicit."""
    result = {"template": template.code, "version": template.version, "sections": []}
    for section in template.sections.select_related("dataset").prefetch_related("columns"):
        metric_columns = []
        field_columns = []
        for col in section.columns.all():
            if col.source_kind == "metric":
                from .models import Metric
                metric = Metric.all_objects.filter(tenant=tenant, code=col.source).first()
                metric_columns.append((col, metric_value(metric, tenant, period) if metric else ""))
            else:
                field_columns.append(col)
        rows = []
        if section.dataset and field_columns:
            for obj in queryset_for(section.dataset, tenant, period)[:10000]:
                rows.append({
                    col.key: resolve_field(obj, col.source) if col.source_kind == "field" else col.source
                    for col in field_columns
                })
        result["sections"].append({
            "key": section.key,
            "heading": section.heading,
            "metrics": {col.key: value for col, value in metric_columns},
            "rows": rows,
        })
    return result
