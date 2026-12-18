"""Naryads opened before add-shop-floor-timer-items-docs get their items 1…n (same rule as services.item_specs),
per-item counts (each bosqich's done / brak filled into the items in order) and the time spent of their closed
time logs."""

from django.db import migrations


def _specs(apps, wo):
    Construction = apps.get_model("konstruktor", "Construction")
    rows = list(
        Construction.objects.filter(project_id=wo.project_id, deleted_at__isnull=True)
        .select_related("product_type")
        .order_by("sort_order", "id")
    )
    if rows:
        specs = [
            {
                "label": " · ".join(x for x in (c.name or c.code or "", c.product_type and c.product_type.name) if x)
                or f"Konstruksiya {n}",
                "size_label": c.size_label,
                "qty": c.count,
                "construction_id": c.pk,
            }
            for n, c in enumerate(rows, 1)
        ]
    else:
        ProjectItem = apps.get_model("projects", "ProjectItem")
        specs = [
            {
                "label": f"{i.product_type.name} {i.area_m2.normalize():f} m²",
                "size_label": "",
                "qty": i.quantity,
                "construction_id": None,
            }
            for i in ProjectItem.objects.filter(project_id=wo.project_id).select_related("product_type").order_by("id")
            if i.quantity > 0
        ]
    if sum(s["qty"] for s in specs) != wo.qty:  # the Loyiha changed since: one item for the whole naryad
        specs = [{"label": (wo.items_text or "Hammasi")[:200], "size_label": "", "qty": wo.qty, "construction_id": None}]
    return specs


def forwards(apps, schema_editor):
    WorkOrder = apps.get_model("production", "WorkOrder")
    WorkOrderItem = apps.get_model("production", "WorkOrderItem")
    OperationItem = apps.get_model("production", "OperationItem")
    for wo in WorkOrder.objects.all().order_by("id"):
        if WorkOrderItem.objects.filter(work_order=wo).exists():
            continue
        items = [
            WorkOrderItem.objects.create(
                work_order=wo, no=n, label=s["label"][:200], size_label=s["size_label"][:60], qty=s["qty"],
                construction_id=s["construction_id"],
            )
            for n, s in enumerate(_specs(apps, wo), 1)
        ]
        for op in wo.operations.all():
            left = {it.pk: it.qty for it in items}
            counts = {it.pk: [0, 0] for it in items}
            for k, want in ((0, op.qty_done), (1, op.qty_scrap)):
                for it in items:
                    n = min(want, left[it.pk])
                    counts[it.pk][k] += n
                    left[it.pk] -= n
                    want -= n
            OperationItem.objects.bulk_create(
                OperationItem(operation=op, item=it, qty_done=counts[it.pk][0], qty_scrap=counts[it.pk][1])
                for it in items
            )
            op.seconds_spent = sum(
                max(int((lg.ended_at - lg.started_at).total_seconds()), 0)
                for lg in op.logs.filter(ended_at__isnull=False)
            )
            op.save(update_fields=["seconds_spent"])


class Migration(migrations.Migration):
    dependencies = [
        ("production", "0003_items_timer_instructions"),
    ]

    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
