"""All writes of the Ish doskasi (add-shop-floor, design D5–D7). Every press locks its bosqich, writes a time
log and tells open boards over /ws/live/ after the commit."""

from __future__ import annotations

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
    OperationStatus,
    TimeLog,
    WorkOrder,
    WorkOrderStatus,
    Workstation,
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


# ------------------------------------------------------------------ Naryad


def _items(project) -> tuple[int, str]:
    rows = list(project.items.select_related("product_type").order_by("id"))
    qty = sum(i.quantity for i in rows)
    text = "; ".join(f"{i.product_type.name} {i.area_m2.normalize():f} m² × {i.quantity}" for i in rows)
    return qty, text[:500]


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
    qty, text = _items(project)
    if qty <= 0:
        raise Conflict("Loyihada buyum yo'q — naryadga son kerak")
    wo = WorkOrder(project=project, qty=qty, items_text=text, notes=notes)
    wo.stamp(actor, created=True)
    wo.save()
    assign_code(wo, "NR")
    Operation.objects.bulk_create(
        Operation(work_order=wo, workstation=ws, sequence=i, qty_planned=qty) for i, ws in enumerate(stations)
    )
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


def _close(log: TimeLog, now, *, qty_done=0, qty_scrap=0, reason="", note="") -> None:
    log.ended_at, log.qty_done, log.qty_scrap, log.pause_reason, log.note = (
        now,
        qty_done,
        qty_scrap,
        reason,
        note,
    )
    log.save()


def _finish(op: Operation, now, actor) -> None:
    """Close the bosqich (and anyone else still on it), then the naryad when it was the last one."""
    op.logs.filter(ended_at__isnull=True).update(ended_at=now)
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
    op: Operation, *, actor, qty_done: int = 0, qty_scrap: int = 0, reason: str = "", note: str = ""
) -> Operation:
    emp = _worker(actor)
    op = _lock(op)
    log = _own_log(op, emp)
    _counts(op, qty_done, qty_scrap)
    now = timezone.now()
    _close(log, now, qty_done=qty_done, qty_scrap=qty_scrap, reason=reason, note=note)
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
def operation_finish(op: Operation, *, actor, qty_done: int, qty_scrap: int = 0, note: str = "") -> Operation:
    emp = _worker(actor)
    op = _lock(op)
    log = _own_log(op, emp)
    _counts(op, qty_done, qty_scrap)
    rest = op.qty_left - qty_done - qty_scrap
    if rest > 0:
        raise Conflict(f"Hali {rest} dona qoldi — qisman bo'lsa «To'xtatish»")
    now = timezone.now()
    _close(log, now, qty_done=qty_done, qty_scrap=qty_scrap, note=note)
    op.qty_done += qty_done
    op.qty_scrap += qty_scrap
    _finish(op, now, actor)
    op.save()
    _publish(work_order_id=op.work_order_id, operation_id=op.pk)
    return op
