"""All writes of the Ish doskasi (add-shop-floor, design D5–D7; add-shop-floor-timer-items-docs D1–D4). Every
press locks its bosqich, writes a time log (with per-item counts and its duration) and tells open boards over
/ws/live/ after the commit."""

from __future__ import annotations

from pathlib import Path

from django.db import transaction
from django.utils import timezone

from apps.chatter.services import event
from apps.core.exceptions import Conflict, DomainError, ValidationFailed
from apps.core.models import assign_code
from apps.core.realtime import publish
from apps.employees.models import Employee, EmployeeStatus
from apps.production.models import (
    LIVE_STATUSES,
    Operation,
    OperationItem,
    OperationStatus,
    TimeLog,
    WorkOrder,
    WorkOrderItem,
    WorkOrderStatus,
    Workstation,
    WorkstationFile,
)

PRODUCTION = "production"  # projects.ProjectStatus.PRODUCTION; compared by value so the hub stays unimported
NO_EMPLOYEE = "Loginingiz xodimga bog'lanmagan — administratorga ayting"


def enabled() -> bool:
    from apps.company.models import Company

    return Company.get().shop_floor_enabled


def _publish(*, work_order_id: int | None = None, operation_id: int | None = None) -> None:
    publish({"type": "shop_floor", "work_order_id": work_order_id, "operation_id": operation_id})


# ------------------------------------------------------------------ Uchastkalar


def workstation_create(*, actor, **fields) -> Workstation:
    ws = Workstation(**fields)
    ws.stamp(actor, created=True)
    ws.save()
    return ws


def workstation_update(ws: Workstation, *, actor, **fields) -> Workstation:
    for k, v in fields.items():
        setattr(ws, k, v)
    ws.stamp(actor)
    ws.save()
    return ws


def workstation_delete(ws: Workstation, *, actor) -> None:
    if ws.operations.filter(work_order__status__in=LIVE_STATUSES).exists():
        raise Conflict("Ochiq naryadlarda bor — avval nofaol qiling")
    ws.soft_delete()


STATION_FILE_EXT = {".pdf", ".png", ".jpg", ".jpeg", ".webp"}
MAX_FILE_BYTES = 25 * 1024 * 1024


def workstation_file_add(ws: Workstation, *, actor, upload) -> WorkstationFile:
    """A PDF or photo of the Uchastka's instructions (design D4)."""
    ext = Path(upload.name).suffix.lower()
    if ext not in STATION_FILE_EXT:
        raise ValidationFailed(
            f"Fayl turi qabul qilinmaydi ({ext or '—'}). Ruxsat: PDF yoki rasm", field="file"
        )
    if upload.size > MAX_FILE_BYTES:
        raise ValidationFailed("Fayl 25 MB dan katta", field="file")
    f = WorkstationFile.objects.create(
        workstation=ws, file=upload, name=Path(upload.name).name[:200], size=upload.size, uploaded_by=actor
    )
    _publish()
    return f


def workstation_file_delete(f: WorkstationFile, *, actor) -> None:
    f.file.delete(save=False)
    f.delete()
    _publish()


# ------------------------------------------------------------------ Naryad


def item_specs(project) -> list[dict]:
    """The naryad's items 1…n (design D2): the Loyiha's Konstruktor constructions when it has any, else its
    item lines. Read through the reverse relations, so neither app is imported here."""
    rows = list(
        project.constructions.filter(deleted_at__isnull=True)
        .select_related("product_type")
        .order_by("sort_order", "id")
    )
    if rows:
        return [
            {
                "label": " · ".join(
                    x for x in (c.name or c.code or "", c.product_type and c.product_type.name) if x
                )
                or f"Konstruksiya {n}",
                "size_label": c.size_label,
                "qty": c.count,
                "construction": c,
            }
            for n, c in enumerate(rows, 1)
        ]
    return [
        {
            "label": f"{i.product_type.name} {i.area_m2.normalize():f} m²",
            "size_label": "",
            "qty": i.quantity,
            "construction": None,
        }
        for i in project.items.select_related("product_type").order_by("id")
        if i.quantity > 0
    ]


def _items_text(specs: list[dict]) -> str:
    text = "; ".join(
        " ".join(x for x in (s["label"], s["size_label"]) if x) + f" × {s['qty']}" for s in specs
    )
    return text[:500]


@transaction.atomic
def work_order_create(*, actor, project, notes: str = "") -> WorkOrder:
    from apps.projects.models import Project

    project = Project.objects.select_for_update(of=("self",)).get(pk=project.pk)  # one live naryad per Loyiha
    if project.status != PRODUCTION:
        raise Conflict("Naryad faqat «Ishlab chiqarishda» holatidagi loyihaga ochiladi")
    live = WorkOrder.objects.filter(project=project, status__in=LIVE_STATUSES).first()
    if live is not None:
        raise Conflict(f"Bu loyihada ochiq naryad bor: {live.code}")
    stations = list(Workstation.objects.filter(is_active=True))
    if not stations:
        raise Conflict("Faol uchastka yo'q — avval uchastkalarni kiriting")
    specs = item_specs(project)
    qty = sum(s["qty"] for s in specs)
    if qty <= 0:
        raise Conflict("Loyihada buyum yo'q — naryadga son kerak")
    wo = WorkOrder(project=project, qty=qty, items_text=_items_text(specs), notes=notes)
    wo.stamp(actor, created=True)
    wo.save()
    assign_code(wo, "NR")
    items = [
        WorkOrderItem.objects.create(
            work_order=wo,
            no=n,
            label=s["label"][:200],
            size_label=s["size_label"][:60],
            qty=s["qty"],
            construction=s["construction"],
        )
        for n, s in enumerate(specs, 1)
    ]
    for i, ws in enumerate(stations):
        op = Operation.objects.create(work_order=wo, workstation=ws, sequence=i, qty_planned=qty)
        OperationItem.objects.bulk_create(OperationItem(operation=op, item=it) for it in items)
    event(project, f"Naryad {wo.code} ochildi: {qty} dona, {len(stations)} bosqich", actor=actor)
    _publish(work_order_id=wo.pk)
    return wo


@transaction.atomic
def work_order_cancel(wo: WorkOrder, *, actor) -> None:
    wo = WorkOrder.objects.select_for_update().get(pk=wo.pk)
    if wo.status != WorkOrderStatus.PLANNED:
        raise Conflict("Ish boshlangan yoki tugagan naryad bekor qilinmaydi")
    wo.status = WorkOrderStatus.CANCELLED
    wo.stamp(actor)
    wo.save(update_fields=["status", "updated_by", "updated_at"])
    event(wo.project, f"Naryad {wo.code} bekor qilindi", actor=actor)
    _publish(work_order_id=wo.pk)


def on_status(project, old: str, new: str, actor) -> None:
    """projects.extensions listener (design D7): a Loyiha entering production gets its naryad. A failure
    (no items, no stations) never blocks the status change: it is noted on the Loyiha instead."""
    if new != PRODUCTION or not enabled():
        return
    if WorkOrder.objects.filter(project=project, status__in=LIVE_STATUSES).exists():
        return
    try:
        with transaction.atomic():
            work_order_create(actor=actor, project=project)
    except DomainError as e:
        event(project, f"Naryad ochilmadi: {e.message}", actor=actor)


# ------------------------------------------------------------------ the buttons (design D5)


def worker_of(actor) -> Employee | None:
    return (
        Employee.objects.filter(user_id=getattr(actor, "pk", None))
        .exclude(status=EmployeeStatus.DISMISSED)
        .first()
    )


def _worker(actor) -> Employee:
    emp = worker_of(actor)
    if emp is None:
        raise Conflict(NO_EMPLOYEE)
    return emp


def _lock(op: Operation) -> Operation:
    return (
        Operation.objects.select_for_update(of=("self",))
        .select_related("work_order", "workstation")
        .get(pk=op.pk)
    )


def _own_log(op: Operation, emp: Employee) -> TimeLog:
    log = op.logs.filter(employee=emp, ended_at__isnull=True).first()
    if log is None:
        raise Conflict("Siz bu ishni boshlamagansiz — avval «Boshlash»")
    return log


def _counts(op: Operation, qty_done: int, qty_scrap: int) -> None:
    if qty_done < 0 or qty_scrap < 0:
        raise ValidationFailed("Son manfiy bo'lmaydi", field="qty_done")
    if qty_done + qty_scrap > op.qty_left:
        raise ValidationFailed(f"Ko'pi bilan {op.qty_left} dona qoldi", field="qty_done")


Split = list[tuple[OperationItem, int, int]]


def _split(op: Operation, qty_done: int, qty_scrap: int, items: list[dict] | None) -> tuple[Split, int, int]:
    """Per-item counts of one press (design D3). Explicit `items` are checked against each item's own left and
    give the totals; without them the totals fill the items in order (done first, then brak)."""
    rows = list(op.item_counts.select_related("item").order_by("item__no"))
    if items:
        by_item = {r.item_id: r for r in rows}
        split: Split = []
        for it in items:
            r = by_item.pop(it["item"], None)
            if r is None:
                raise ValidationFailed("Bu naryadda bunday buyum yo'q (yoki ikki marta)", field="items")
            d, sc = it.get("qty_done", 0), it.get("qty_scrap", 0)
            if d < 0 or sc < 0:
                raise ValidationFailed("Son manfiy bo'lmaydi", field="items")
            if d + sc > r.qty_left:
                raise ValidationFailed(
                    f"{r.item.no}-buyum: ko'pi bilan {r.qty_left} dona qoldi", field="items"
                )
            if d or sc:
                split.append((r, d, sc))
        return split, sum(d for _, d, _ in split), sum(sc for _, _, sc in split)
    left = {r.pk: r.qty_left for r in rows}
    take: dict[int, list[int]] = {r.pk: [0, 0] for r in rows}
    for k, want in ((0, qty_done), (1, qty_scrap)):
        for r in rows:
            n = min(want, left[r.pk])
            take[r.pk][k] += n
            left[r.pk] -= n
            want -= n
    return [(r, *take[r.pk]) for r in rows if any(take[r.pk])], qty_done, qty_scrap


def _apply(split: Split) -> list[dict]:
    for r, d, sc in split:
        r.qty_done += d
        r.qty_scrap += sc
        r.save(update_fields=["qty_done", "qty_scrap"])
    return [{"item": r.item_id, "no": r.item.no, "qty_done": d, "qty_scrap": sc} for r, d, sc in split]


def _seconds(log: TimeLog, now) -> int:
    return max(int((now - log.started_at).total_seconds()), 0)


def _close(
    op: Operation, log: TimeLog, now, *, qty_done=0, qty_scrap=0, reason="", note="", items=()
) -> None:
    log.ended_at, log.qty_done, log.qty_scrap, log.pause_reason, log.note, log.items = (
        now,
        qty_done,
        qty_scrap,
        reason,
        note,
        list(items),
    )
    log.save()
    op.seconds_spent += _seconds(log, now)  # the timer (design D1); the caller saves op


def _finish(op: Operation, now, actor) -> None:
    """Close the bosqich (and anyone else still on it), then the naryad when it was the last one."""
    for log in op.logs.filter(ended_at__isnull=True):
        _close(op, log, now)
    op.status, op.finished_at = OperationStatus.DONE, now
    wo = op.work_order
    if not wo.operations.exclude(pk=op.pk).exclude(status=OperationStatus.DONE).exists():
        wo.status, wo.finished_at = WorkOrderStatus.DONE, now
        wo.save(update_fields=["status", "finished_at", "updated_at"])
        event(wo.project, f"Naryad {wo.code} bajarildi — barcha bosqichlar tayyor", actor=actor)


@transaction.atomic
def operation_start(op: Operation, *, actor) -> Operation:
    emp = _worker(actor)
    op = _lock(op)
    wo = op.work_order
    if wo.status not in LIVE_STATUSES:
        raise Conflict("Naryad yopilgan")
    if op.status == OperationStatus.DONE or op.qty_left == 0:
        raise Conflict("Bu bosqichda qolgan ish yo'q")
    busy = (
        TimeLog.objects.filter(employee=emp, ended_at__isnull=True)
        .select_related("operation__work_order", "operation__workstation")
        .first()
    )
    if busy is not None:
        if busy.operation_id == op.pk:
            raise Conflict("Siz bu ishni allaqachon boshlagansiz")
        o = busy.operation
        raise Conflict(f"Avval «{o.work_order.code} · {o.workstation.name}» ishini to'xtating")
    now = timezone.now()
    TimeLog.objects.create(operation=op, employee=emp, started_at=now)
    op.status = OperationStatus.RUNNING
    op.started_at = op.started_at or now
    op.save(update_fields=["status", "started_at"])
    if wo.status == WorkOrderStatus.PLANNED:
        wo.status, wo.started_at = WorkOrderStatus.IN_PROGRESS, now
        wo.save(update_fields=["status", "started_at", "updated_at"])
        event(wo.project, f"Naryad {wo.code}: ish boshlandi ({op.workstation.name})", actor=actor)
    _publish(work_order_id=wo.pk, operation_id=op.pk)
    return op


@transaction.atomic
def operation_pause(
    op: Operation,
    *,
    actor,
    qty_done: int = 0,
    qty_scrap: int = 0,
    reason: str = "",
    note: str = "",
    items: list[dict] | None = None,
) -> Operation:
    emp = _worker(actor)
    op = _lock(op)
    log = _own_log(op, emp)
    split, qty_done, qty_scrap = _split(op, qty_done, qty_scrap, items)
    _counts(op, qty_done, qty_scrap)
    now = timezone.now()
    _close(
        op, log, now, qty_done=qty_done, qty_scrap=qty_scrap, reason=reason, note=note, items=_apply(split)
    )
    op.qty_done += qty_done
    op.qty_scrap += qty_scrap
    if op.qty_left == 0:
        _finish(op, now, actor)
    else:
        others = op.logs.filter(ended_at__isnull=True).exists()
        op.status = OperationStatus.RUNNING if others else OperationStatus.PAUSED
    op.save()
    _publish(work_order_id=op.work_order_id, operation_id=op.pk)
    return op


@transaction.atomic
def operation_finish(
    op: Operation,
    *,
    actor,
    qty_done: int = 0,
    qty_scrap: int = 0,
    note: str = "",
    items: list[dict] | None = None,
) -> Operation:
    emp = _worker(actor)
    op = _lock(op)
    log = _own_log(op, emp)
    split, qty_done, qty_scrap = _split(op, qty_done, qty_scrap, items)
    _counts(op, qty_done, qty_scrap)
    rest = op.qty_left - qty_done - qty_scrap
    if rest > 0:
        raise Conflict(f"Hali {rest} dona qoldi — qisman bo'lsa «To'xtatish»")
    now = timezone.now()
    _close(op, log, now, qty_done=qty_done, qty_scrap=qty_scrap, note=note, items=_apply(split))
    op.qty_done += qty_done
    op.qty_scrap += qty_scrap
    _finish(op, now, actor)
    op.save()
    _publish(work_order_id=op.work_order_id, operation_id=op.pk)
    return op
