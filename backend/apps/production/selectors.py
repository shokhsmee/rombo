"""Reads of the Ish doskasi: the board a tablet shows (one request, a handful of queries)."""

from __future__ import annotations

from collections import defaultdict

from django.db.models import Count, F, Q

from apps.production.models import (
    LIVE_STATUSES,
    Operation,
    OperationStatus,
    PauseReason,
    TimeLog,
    WorkOrder,
    Workstation,
)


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


def _card(op: Operation, prev: Operation | None, open_logs: list[TimeLog], me_id: int | None) -> dict:
    wo = op.work_order
    mine = next((lg for lg in open_logs if lg.employee_id == me_id), None)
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
    }


def _ops(qs):
    return qs.select_related("work_order__project", "workstation")


def _prev_of(ops: list[Operation]) -> dict[int, Operation]:
    """The bosqich before each one, in its naryad's line order."""
    wo_ids = {o.work_order_id for o in ops}
    by_wo: dict[int, list[Operation]] = defaultdict(list)
    for o in Operation.objects.filter(work_order_id__in=wo_ids).select_related("workstation"):
        by_wo[o.work_order_id].append(o)
    prev = {}
    for line in by_wo.values():
        line.sort(key=lambda o: (o.sequence, o.pk))
        for a, b in zip(line, line[1:], strict=False):
            prev[b.pk] = a
    return prev


def _cards(ops: list[Operation], me_id: int | None) -> list[dict]:
    prev, logs = _prev_of(ops), _open_logs([o.pk for o in ops])
    return [_card(o, prev.get(o.pk), logs.get(o.pk, []), me_id) for o in ops]


def board(*, worker, workstation_id: int | None) -> dict:
    live = Q(operations__work_order__status__in=LIVE_STATUSES) & ~Q(operations__status=OperationStatus.DONE)
    stations = Workstation.objects.filter(is_active=True).annotate(
        queue=Count("operations", filter=live),
        running=Count("operations", filter=live & Q(operations__status=OperationStatus.RUNNING)),
    )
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
    return {
        "workstations": [
            {"id": s.pk, "name": s.name, "queue": s.queue, "running": s.running} for s in stations
        ],
        "worker": {"id": worker.pk, "name": worker.name} if worker else None,
        "mine": _cards(mine, me_id),
        "queue": _cards(queue, me_id),
        "pause_reasons": [{"value": v, "label": lbl} for v, lbl in PauseReason.choices],
    }


def overview() -> list[dict]:
    """The master's view: every live naryad with each bosqich's progress, by deadline."""
    orders = (
        WorkOrder.objects.filter(status__in=LIVE_STATUSES)
        .select_related("project")
        .prefetch_related("operations__workstation")
        .order_by(F("project__deadline").asc(nulls_last=True), "id")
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
