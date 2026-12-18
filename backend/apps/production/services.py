"""All writes of the Ish doskasi (add-shop-floor, design D5–D7; add-shop-floor-timer-items-docs D1–D4;
add-shop-floor-stages D1–D4). Every press locks its bosqich, checks its start rule, writes a time log (with
per-item counts and its duration) and tells open boards over /ws/live/ after the commit. Sifat nazorati:
templates on the Uchastka are copied into each bosqich; required open checks block finishing it."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from apps.chatter.services import event
from apps.core.exceptions import Conflict, DomainError, ValidationFailed
from apps.core.models import assign_code
from apps.core.realtime import publish
from apps.employees.models import Employee, EmployeeStatus
from apps.production.models import (
    LIVE_STATUSES,
    CheckKind,
    CheckResult,
    Operation,
    OperationItem,
    OperationStatus,
    QualityCheck,
    QualityCheckTemplate,
    TimeLog,
    WorkOrder,
    WorkOrderItem,
    WorkOrderStatus,
    Workstation,
    WorkstationFile,
)
from apps.production.selectors import gate, prev_in_line

PRODUCTION = "production"  # projects.ProjectStatus.PRODUCTION; compared by value so the hub stays unimported
NO_EMPLOYEE = "Loginingiz xodimga bog'lanmagan — administratorga ayting"


def enabled() -> bool:
    from apps.company.models import Company

    return Company.get().shop_floor_enabled


def _publish(*, work_order_id: int | None = None, operation_id: int | None = None) -> None:
    publish({"type": "shop_floor", "work_order_id": work_order_id, "operation_id": operation_id})


# ------------------------------------------------------------------ Uchastkalar


@transaction.atomic
def workstation_create(*, actor, checks: list[dict] | None = None, **fields) -> Workstation:
    ws = Workstation(**fields)
    if "sort_order" not in fields:  # a new Uchastka goes to the end of the line
        last = Workstation.objects.aggregate(m=Max("sort_order"))["m"] or 0
        ws.sort_order = last + 10
    ws.stamp(actor, created=True)
    ws.save()
    if checks:
        _sync_templates(ws, checks, actor=actor)
    _publish()
    return ws


@transaction.atomic
def workstation_update(ws: Workstation, *, actor, checks: list[dict] | None = None, **fields) -> Workstation:
    for k, v in fields.items():
        setattr(ws, k, v)
    ws.stamp(actor)
    ws.save()
    if checks is not None:
        _sync_templates(ws, checks, actor=actor)
    _publish()
    return ws


@transaction.atomic
def workstation_reorder(*, actor, ids: list[int]) -> None:
    """The line order (design D4): 10, 20, 30… in the order given. Applies to naryads opened afterwards."""
    if len(set(ids)) != len(ids):
        raise ValidationFailed("Uchastka ikki marta berilgan", field="ids")
    found = set(Workstation.objects.filter(pk__in=ids).values_list("pk", flat=True))
    if found != set(ids):
        raise ValidationFailed("Bunday uchastka yo'q", field="ids")
    for i, pk in enumerate(ids, 1):
        Workstation.objects.filter(pk=pk).update(
            sort_order=i * 10, updated_by=actor, updated_at=timezone.now()
        )
    _publish()


# ------------------------------------------------------------------ Sifat nazorati (design D3)

CHECK_FIELDS = ("title", "kind", "unit", "min_value", "max_value", "required")


def _limits(row: dict) -> dict:
    """A template's (or one-off check's) fields, cleaned: a yes / no check has no unit or limits."""
    title = (row.get("title") or "").strip()
    if not title:
        raise ValidationFailed("Tekshiruv nomini yozing", field="title")
    kind = row.get("kind") or CheckKind.CHECK
    lo, hi = row.get("min_value"), row.get("max_value")
    if kind == CheckKind.CHECK:
        unit, lo, hi = "", None, None
    else:
        unit = (row.get("unit") or "").strip()
        if lo is not None and hi is not None and lo > hi:
            raise ValidationFailed(f"«{title}»: kamida ko'pi bilandan katta", field="min_value")
    return {
        "title": title[:200],
        "kind": kind,
        "unit": unit[:20],
        "min_value": lo,
        "max_value": hi,
        "required": bool(row.get("required", True)),
    }


def _copy(t: QualityCheckTemplate, op: Operation) -> QualityCheck:
    return QualityCheck(
        operation=op, template=t, sort_order=t.sort_order, **{f: getattr(t, f) for f in CHECK_FIELDS}
    )


def _sync_templates(ws: Workstation, rows: list[dict], *, actor) -> None:
    """The Uchastka's checklist as the form sends it: rows with `id` are updated, without are created, missing
    ones deleted. New templates reach bosqichlar of live naryads that have not started; existing checks keep
    what they were done against."""
    have = {t.pk: t for t in ws.check_templates.all()}
    keep, added, changed = set(), [], []
    for i, row in enumerate(rows):
        data = _limits(row) | {"sort_order": (i + 1) * 10}
        pk = row.get("id")
        if pk:
            t = have.get(pk)
            if t is None:
                raise ValidationFailed("Bu uchastkada bunday tekshiruv yo'q", field=f"checks.{i}.id")
            if any(getattr(t, k) != v for k, v in data.items()):
                for k, v in data.items():
                    setattr(t, k, v)
                t.save()
                changed.append(t.title)
            keep.add(pk)
        else:
            added.append(QualityCheckTemplate.objects.create(workstation=ws, **data))
    gone = [t for pk, t in have.items() if pk not in keep]
    for t in gone:
        t.delete()
    if added:
        waiting = Operation.objects.filter(
            workstation=ws,
            work_order__status__in=LIVE_STATUSES,
            status=OperationStatus.PENDING,
            started_at__isnull=True,
        )
        QualityCheck.objects.bulk_create(_copy(t, op) for op in waiting for t in added)
    parts = [f"+ {t.title}" for t in added] + [f"~ {x}" for x in changed] + [f"− {t.title}" for t in gone]
    if parts:
        event(ws, "Sifat nazorati: " + "; ".join(parts), actor=actor)


def _fmt(d: Decimal | None) -> str:
    return "" if d is None else f"{d.normalize():f}"


def _bounds(c: QualityCheck) -> str:
    lo, hi = _fmt(c.min_value), _fmt(c.max_value)
    rng = f"{lo}–{hi}" if lo and hi else f"≥ {lo}" if lo else f"≤ {hi}" if hi else ""
    return f"{rng} {c.unit}".strip()


def _lock_live(op: Operation) -> Operation:
    op = _lock(op)
    if op.work_order.status not in LIVE_STATUSES:
        raise Conflict("Naryad yopilgan")
    if op.status == OperationStatus.DONE:
        raise Conflict("Bosqich tugagan — tekshiruvni o'zgartirib bo'lmaydi")
    return op


@transaction.atomic
def quality_check_record(
    check: QualityCheck, *, actor, result: str | None = None, value: Decimal | None = None, note: str = ""
) -> QualityCheck:
    """The worker ticks a check or enters a measure. A measure passes inside its limits; a fail needs a note
    and goes to the Loyiha's history. `result: ""` with no value clears the check."""
    op = _lock_live(check.operation)
    c = QualityCheck.objects.select_for_update().get(pk=check.pk)
    note = (note or "").strip()
    if c.kind == CheckKind.MEASURE and value is not None:
        bad = (c.min_value is not None and value < c.min_value) or (
            c.max_value is not None and value > c.max_value
        )
        result = CheckResult.FAIL if bad else CheckResult.PASS
    elif result == CheckResult.OPEN:
        value = None
    elif c.kind == CheckKind.MEASURE:
        raise ValidationFailed("O'lchovni kiriting", field="value")
    elif result not in (CheckResult.PASS, CheckResult.FAIL):
        raise ValidationFailed("«Ha» yoki «Yo'q»ni tanlang", field="result")
    else:
        value = None
    if result == CheckResult.FAIL and not note:
        raise ValidationFailed("Nosozlik sababini yozing", field="note")
    was = (c.result, c.value, c.note)
    c.result, c.value, c.note = result, value, note[:300]
    c.checked_by, c.checked_at = (actor, timezone.now()) if result else (None, None)
    c.save()
    if result == CheckResult.FAIL and (c.result, c.value, c.note) != was:
        got = f"{_fmt(value)} {c.unit}".strip() if value is not None else "yo'q"
        rng = f" (ruxsat {_bounds(c)})" if _bounds(c) else ""
        wo = op.work_order
        event(
            wo.project,
            f"{wo.code} · {op.workstation.name}: sifat — «{c.title}» {got}{rng}: {c.note}",
            actor=actor,
        )
    _publish(work_order_id=op.work_order_id, operation_id=op.pk)
    return c


@transaction.atomic
def quality_check_add(op: Operation, *, actor, **fields) -> QualityCheck:
    """A one-off check on one naryad's bosqich (the master's, design D3)."""
    op = _lock_live(op)
    last = op.checks.aggregate(m=Max("sort_order"))["m"] or 0
    c = QualityCheck.objects.create(operation=op, sort_order=last + 10, **_limits(fields))
    _publish(work_order_id=op.work_order_id, operation_id=op.pk)
    return c


def _require_checks(op: Operation) -> None:
    open_ = list(op.checks.filter(required=True, result=CheckResult.OPEN).values_list("title", flat=True))
    if open_:
        raise Conflict("Sifat nazorati to'liq emas: " + ", ".join(open_))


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
    stations = list(Workstation.objects.filter(is_active=True).prefetch_related("check_templates"))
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
        QualityCheck.objects.bulk_create(_copy(t, op) for t in ws.check_templates.all())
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
    arrived = gate(op, prev_in_line(op)).arrived  # `after_previous`: no more than handed over (design D1)
    if arrived is not None and qty_done + qty_scrap > arrived:
        raise ValidationFailed(f"Oldingi bosqichdan {arrived} dona keldi", field="qty_done")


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
    g = gate(op, prev_in_line(op))
    if not g.ready:
        raise Conflict(g.waiting)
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
    if qty_done + qty_scrap == op.qty_left:  # this pause completes the bosqich: it is a finish
        _require_checks(op)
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
    _require_checks(op)
    now = timezone.now()
    _close(op, log, now, qty_done=qty_done, qty_scrap=qty_scrap, note=note, items=_apply(split))
    op.qty_done += qty_done
    op.qty_scrap += qty_scrap
    _finish(op, now, actor)
    op.save()
    _publish(work_order_id=op.work_order_id, operation_id=op.pk)
    return op
