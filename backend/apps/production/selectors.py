"""Reads of the Ish doskasi: the board a tablet shows (one request, a handful of queries). Readiness of a
bosqich (start rules) and its quality checks: add-shop-floor-stages."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from django.db.models import F, Prefetch, Q
from django.utils import timezone

from apps.production.models import (
    LIVE_STATUSES,
    CheckResult,
    Operation,
    OperationItem,
    OperationStatus,
    PauseReason,
    QualityCheck,
    StartRule,
    TimeLog,
    WorkOrder,
    Workstation,
)

# ------------------------------------------------------------------ start rules (add-shop-floor-stages D1)


@dataclass(frozen=True)
class Gate:
    ready: bool
    waiting: str = ""  # "Kutilmoqda: Kesish 2/5" when not ready
    arrived: int | None = None  # pieces handed over and not used yet; None = no cap


def _counts_in_line(ws) -> bool:
    """A bosqich of a switched-off (or archived) Uchastka never blocks the line."""
    return ws.is_active and ws.deleted_at is None


def gate(op: Operation, prev: Operation | None) -> Gate:
    """May a worker start `op` now, and how many pieces may a press count? `prev` = the nearest earlier
    bosqich of the naryad whose Uchastka is active."""
    rule = op.workstation.start_rule
    if prev is None or prev.status == OperationStatus.DONE or rule == StartRule.FREE:
        return Gate(True)
    waiting = f"Kutilmoqda: {prev.workstation.name} {prev.qty_done}/{prev.qty_planned}"
    if rule == StartRule.AFTER_PREVIOUS_DONE:
        return Gate(False, waiting)
    arrived = max(prev.qty_done - op.qty_done - op.qty_scrap, 0)
    return Gate(arrived > 0, "" if arrived else waiting, arrived)


def prev_in_line(op: Operation) -> Operation | None:
    """The bosqich before `op` in its naryad (by sequence) whose Uchastka is active."""
    return (
        Operation.objects.filter(
            work_order_id=op.work_order_id,
            workstation__is_active=True,
            workstation__deleted_at__isnull=True,
        )
        .filter(Q(sequence__lt=op.sequence) | Q(sequence=op.sequence, pk__lt=op.pk))
        .select_related("workstation")
        .order_by("-sequence", "-pk")
        .first()
    )


def _prev_map(lines) -> dict[int, Operation]:
    """{op id: its previous bosqich} for whole naryad lines (each a list of its operations, with
    workstation)."""
    prev: dict[int, Operation] = {}
    for line in lines:
        last = None
        for o in sorted(line, key=lambda o: (o.sequence, o.pk)):
            if last is not None:
                prev[o.pk] = last
            if _counts_in_line(o.workstation):
                last = o
    return prev


def _ref_project(p) -> dict:
    return {
        "id": p.pk,
        "code": p.code,
        "name": p.name,
        "deadline": p.deadline.isoformat() if p.deadline else None,
    }


def _open_logs(op_ids) -> dict[int, list[TimeLog]]:
    out: dict[int, list[TimeLog]] = defaultdict(list)
    for log in (
        TimeLog.objects.filter(operation_id__in=op_ids, ended_at__isnull=True)
        .select_related("employee")
        .order_by("started_at")
    ):
        out[log.operation_id].append(log)
    return out


def _item_rows(op: Operation) -> list[dict]:
    return [
        {
            "id": r.item_id,
            "no": r.item.no,
            "label": r.item.label,
            "size_label": r.item.size_label,
            "qty": r.item.qty,
            "qty_done": r.qty_done,
            "qty_scrap": r.qty_scrap,
            "qty_left": r.qty_left,
            "has_drawing": r.item.construction_id is not None,
        }
        for r in op.item_counts.all()
    ]


def _num(d):
    return None if d is None else float(d)


def check_row(c: QualityCheck) -> dict:
    u = c.checked_by
    return {
        "id": c.pk,
        "title": c.title,
        "kind": c.kind,
        "unit": c.unit,
        "min_value": _num(c.min_value),
        "max_value": _num(c.max_value),
        "required": c.required,
        "result": c.result,
        "value": _num(c.value),
        "note": c.note,
        "checked_by": (u.get_full_name() or u.username) if u else None,
        "checked_at": c.checked_at.isoformat() if c.checked_at else None,
        "one_off": c.template_id is None,
    }


def _card(op: Operation, prev: Operation | None, open_logs: list[TimeLog], me_id: int | None) -> dict:
    wo = op.work_order
    mine = next((lg for lg in open_logs if lg.employee_id == me_id), None)
    g = gate(op, prev)
    return {
        "id": op.pk,
        "status": op.status,
        "status_label": op.get_status_display(),
        "workstation": {"id": op.workstation_id, "name": op.workstation.name},
        "sequence": op.sequence,
        "qty_planned": op.qty_planned,
        "qty_done": op.qty_done,
        "qty_scrap": op.qty_scrap,
        "qty_left": op.qty_left,
        "seconds_spent": op.seconds_spent,
        "items": _item_rows(op),
        "prev": {"name": prev.workstation.name, "qty_done": prev.qty_done, "qty_planned": prev.qty_planned}
        if prev
        else None,
        "work_order": {
            "id": wo.pk,
            "code": wo.code,
            "status": wo.status,
            "qty": wo.qty,
            "items_text": wo.items_text,
            "notes": wo.notes,
            "project": _ref_project(wo.project),
        },
        "workers": [
            {"id": lg.employee_id, "name": lg.employee.name, "since": lg.started_at.isoformat()}
            for lg in open_logs
        ],
        "mine": {"since": mine.started_at.isoformat()} if mine else None,
        "ready": g.ready,
        "waiting": g.waiting,
        "arrived": g.arrived,
        "checks": [check_row(c) for c in op.checks.all()],
    }


def _ops(qs):
    return qs.select_related("work_order__project", "workstation").prefetch_related(
        Prefetch("item_counts", queryset=OperationItem.objects.select_related("item").order_by("item__no")),
        Prefetch("checks", queryset=QualityCheck.objects.select_related("checked_by")),
    )


def _prev_of(ops: list[Operation]) -> dict[int, Operation]:
    """The bosqich before each one, in its naryad's line order."""
    wo_ids = {o.work_order_id for o in ops}
    by_wo: dict[int, list[Operation]] = defaultdict(list)
    for o in Operation.objects.filter(work_order_id__in=wo_ids).select_related("workstation"):
        by_wo[o.work_order_id].append(o)
    return _prev_map(by_wo.values())


def _cards(ops: list[Operation], me_id: int | None) -> list[dict]:
    prev, logs = _prev_of(ops), _open_logs([o.pk for o in ops])
    return [_card(o, prev.get(o.pk), logs.get(o.pk, []), me_id) for o in ops]


def _station_counts() -> dict[int, dict[str, int]]:
    """Per Uchastka: ready cards (the badge), waiting cards and running ones, from every live bosqich not
    done."""
    live = list(
        Operation.objects.filter(work_order__status__in=LIVE_STATUSES)
        .select_related("workstation")
        .only(
            "id",
            "work_order_id",
            "sequence",
            "status",
            "qty_done",
            "qty_scrap",
            "qty_planned",
            "workstation__id",
            "workstation__name",
            "workstation__start_rule",
            "workstation__is_active",
            "workstation__deleted_at",
        )
    )
    by_wo: dict[int, list[Operation]] = defaultdict(list)
    for o in live:
        by_wo[o.work_order_id].append(o)
    prev = _prev_map(by_wo.values())
    out: dict[int, dict[str, int]] = defaultdict(lambda: {"queue": 0, "waiting": 0, "running": 0})
    for o in live:
        if o.status == OperationStatus.DONE:
            continue
        c = out[o.workstation_id]
        if gate(o, prev.get(o.pk)).ready or o.status == OperationStatus.RUNNING:
            c["queue"] += 1
        else:
            c["waiting"] += 1
        if o.status == OperationStatus.RUNNING:
            c["running"] += 1
    return out


def board(*, worker, workstation_id: int | None) -> dict:
    stations = Workstation.objects.filter(is_active=True).prefetch_related("files")
    counts = _station_counts()
    me_id = worker.pk if worker else None
    mine = []
    if worker is not None:
        mine = list(
            _ops(Operation.objects.filter(logs__employee=worker, logs__ended_at__isnull=True)).distinct()
        )
    queue = []
    if workstation_id:
        queue = list(
            _ops(
                Operation.objects.filter(
                    workstation_id=workstation_id,
                    work_order__status__in=LIVE_STATUSES,
                ).exclude(status=OperationStatus.DONE)
            ).order_by(F("work_order__project__deadline").asc(nulls_last=True), "work_order_id")
        )
    cards = _cards(queue, me_id)
    # ready work first (design D2): the first card is always one the worker can start
    cards.sort(key=lambda c: not (c["ready"] or c["workers"]))
    return {
        # the tablet's clock may be off: timers count from this (design D1)
        "now": timezone.now().isoformat(),
        "workstations": [
            {
                "id": s.pk,
                "name": s.name,
                "start_rule": s.start_rule,
                **counts.get(s.pk, {"queue": 0, "waiting": 0, "running": 0}),
                "instructions": s.instructions,
                "files": [{"id": f.pk, "name": f.name, "size": f.size} for f in s.files.all()],
            }
            for s in stations
        ],
        "worker": {"id": worker.pk, "name": worker.name} if worker else None,
        "mine": _cards(mine, me_id),
        "queue": cards,
        "pause_reasons": [{"value": v, "label": lbl} for v, lbl in PauseReason.choices],
    }


def overview() -> list[dict]:
    """The master's view: every live naryad with each bosqich's progress, by deadline."""
    orders = list(
        WorkOrder.objects.filter(status__in=LIVE_STATUSES)
        .select_related("project")
        .prefetch_related("operations__workstation", "operations__checks")
        .order_by(F("project__deadline").asc(nulls_last=True), "id")
    )
    running = _open_logs([o.pk for wo in orders for o in wo.operations.all()])
    prev = _prev_map(list(wo.operations.all()) for wo in orders)

    def waits(o: Operation) -> bool:
        return (
            o.status in (OperationStatus.PENDING, OperationStatus.PAUSED)
            and not gate(o, prev.get(o.pk)).ready
        )

    return [
        {
            "id": wo.pk,
            "code": wo.code,
            "status": wo.status,
            "status_label": wo.get_status_display(),
            "qty": wo.qty,
            "items_text": wo.items_text,
            "project": _ref_project(wo.project),
            "operations": [
                {
                    "id": o.pk,
                    "workstation": o.workstation.name,
                    "status": o.status,
                    "qty_done": o.qty_done,
                    "qty_scrap": o.qty_scrap,
                    "qty_planned": o.qty_planned,
                    "seconds_spent": o.seconds_spent,
                    "running_since": [lg.started_at.isoformat() for lg in running.get(o.pk, [])],
                    "blocked": waits(o),
                    "checks_failed": sum(c.result == CheckResult.FAIL for c in o.checks.all()),
                    "checks_open": sum(c.required and c.result == CheckResult.OPEN for c in o.checks.all()),
                }
                for o in sorted(wo.operations.all(), key=lambda o: (o.sequence, o.pk))
            ],
        }
        for wo in orders
    ]


def candidates():
    """Loyihas in production without a live naryad (opened before the switch was on)."""
    from apps.projects.models import Project

    return (
        Project.objects.filter(status="production")
        .exclude(work_orders__status__in=LIVE_STATUSES)
        .order_by(F("deadline").asc(nulls_last=True), "id")
    )


def work_order_docs(wo: WorkOrder) -> dict:
    """What the worker opens from a card (add-shop-floor-timer-items-docs D4/D5): the items with their
    construction's drawing data and the Loyiha's file names. No prices."""
    items = []
    for it in wo.items.select_related("construction__system").order_by("no"):
        c = it.construction if it.construction and it.construction.deleted_at is None else None
        sys = c.system if c else None
        items.append(
            {
                "id": it.pk,
                "no": it.no,
                "label": it.label,
                "size_label": it.size_label,
                "qty": it.qty,
                "construction": {
                    "id": c.pk,
                    "code": c.code,
                    "name": c.name,
                    "system": sys.name,
                    "design": c.design,
                    "result": c.result,
                    "notes": c.notes,
                    "widths": {
                        "frame": float(sys.frame_width),
                        "mullion": float(sys.mullion_width),
                        "sash": float(sys.sash_width),
                        "overlap": float(sys.sash_overlap),
                        "shtulp": float(sys.shtulp_gap),
                    },
                }
                if c
                else None,
            }
        )
    from apps.pricing.models import (
        PriceListItem,
    )  # names only: the drawing labels its glass like the office print

    glass_ids = {
        g["item"]
        for it in items
        if it["construction"]
        for g in it["construction"]["result"].get("glass", [])
        if g.get("item")
    }
    glass_names = {
        str(k): v for k, v in PriceListItem.objects.filter(pk__in=glass_ids).values_list("pk", "name")
    }
    p = wo.project
    return {
        "id": wo.pk,
        "glass_names": glass_names,
        "code": wo.code,
        "project": _ref_project(p),
        "notes": wo.notes,
        "items": items,
        "files": [{"id": f.pk, "name": f.name, "size": f.size} for f in p.files.all()],
    }
