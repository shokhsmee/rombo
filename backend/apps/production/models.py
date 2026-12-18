"""Ish doskasi (add-shop-floor): Uchastkalar (workstations), Naryadlar (work orders, one per Loyiha), their
Bosqichlar (operations, one per Uchastka) and the workers' time logs. Items, per-item counts, the timer
and the Uchastka's instructions: add-shop-floor-timer-items-docs. Start rules (blockers) and Sifat nazorati
(quality checks): add-shop-floor-stages.
Writes only in services.py."""

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models

from apps.core.models import AuditModel, SoftDeleteModel


class StartRule(models.TextChoices):
    """When a bosqich may start (add-shop-floor-stages D1)."""

    FREE = "free", "Darhol"
    AFTER_PREVIOUS = "after_previous", "Oldingi bosqich topshirgach"
    AFTER_PREVIOUS_DONE = "after_previous_done", "Oldingi bosqich tugagach"


class Workstation(AuditModel, SoftDeleteModel):
    """Uchastka: one place on the line (Kesish, Payvandlash…). Active ones, in order, are a naryad's route."""

    TRACK = {"name": "Nomi", "sort_order": "Tartib", "is_active": "Faol", "start_rule": "Boshlash sharti"}
    CHATTER_NAME = "Uchastka"

    name = models.CharField("Nomi", max_length=100)
    sort_order = models.PositiveSmallIntegerField("Tartib", default=0)
    is_active = models.BooleanField("Faol", default=True, db_index=True)
    instructions = models.TextField("Ko'rsatma", blank=True, default="")
    start_rule = models.CharField(
        "Boshlash sharti", max_length=20, choices=StartRule.choices, default=StartRule.AFTER_PREVIOUS
    )

    class Meta:
        ordering = ["sort_order", "id"]
        verbose_name = "Uchastka"
        verbose_name_plural = "Uchastkalar"

    def __str__(self):
        return self.name


def station_file_path(instance, filename: str) -> str:
    return f"production/stations/{instance.workstation_id}/{filename}"


class WorkstationFile(models.Model):
    """A PDF or photo of the Uchastka's instructions (how to cut, weld…). Downloaded only through the API."""

    workstation = models.ForeignKey(Workstation, on_delete=models.CASCADE, related_name="files")
    file = models.FileField(upload_to=station_file_path, max_length=300)
    name = models.CharField(max_length=200)
    size = models.PositiveIntegerField(default=0)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.name


class WorkOrderStatus(models.TextChoices):
    PLANNED = "planned", "Rejada"
    IN_PROGRESS = "in_progress", "Jarayonda"
    DONE = "done", "Tayyor"
    CANCELLED = "cancelled", "Bekor qilindi"


LIVE_STATUSES = (WorkOrderStatus.PLANNED, WorkOrderStatus.IN_PROGRESS)


class WorkOrder(AuditModel, SoftDeleteModel):
    """Naryad: the Loyiha's pieces going through the line as one batch (design D2)."""

    TRACK = {"status": "Holat", "qty": "Soni", "notes": "Izoh"}
    CHATTER_NAME = "Naryad"

    code = models.CharField(max_length=20, unique=True, null=True, editable=False)  # NR-00001
    project = models.ForeignKey("projects.Project", on_delete=models.PROTECT, related_name="work_orders")
    status = models.CharField(
        max_length=20, choices=WorkOrderStatus.choices, default=WorkOrderStatus.PLANNED, db_index=True
    )
    qty = models.PositiveIntegerField("Soni (dona)", validators=[MinValueValidator(1)])
    items_text = models.CharField("Buyumlar", max_length=500, blank=True, default="")
    notes = models.TextField(blank=True, default="")
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-id"]
        verbose_name = "Naryad"
        verbose_name_plural = "Naryadlar"

    def __str__(self):
        return self.code or f"NR #{self.pk}"


class WorkOrderItem(models.Model):
    """Item 1…n of a naryad, written when it opens (design D2): a Konstruktor construction, else an
    item line."""

    work_order = models.ForeignKey(WorkOrder, on_delete=models.CASCADE, related_name="items")
    no = models.PositiveSmallIntegerField()
    label = models.CharField(max_length=200)
    size_label = models.CharField(max_length=60, blank=True, default="")
    qty = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    construction = models.ForeignKey(
        "konstruktor.Construction", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )

    class Meta:
        ordering = ["work_order_id", "no"]
        constraints = [models.UniqueConstraint(fields=["work_order", "no"], name="workorderitem_unique_no")]

    def __str__(self):
        return f"{self.no}. {self.label} × {self.qty}"


class OperationStatus(models.TextChoices):
    PENDING = "pending", "Navbatda"
    RUNNING = "running", "Jarayonda"
    PAUSED = "paused", "To'xtatilgan"
    DONE = "done", "Tayyor"


class Operation(models.Model):
    """Bosqich: one Uchastka's share of a naryad. Counts are sums of its time logs (design D6)."""

    work_order = models.ForeignKey(WorkOrder, on_delete=models.CASCADE, related_name="operations")
    workstation = models.ForeignKey(Workstation, on_delete=models.PROTECT, related_name="operations")
    sequence = models.PositiveSmallIntegerField(default=0)
    status = models.CharField(
        max_length=20, choices=OperationStatus.choices, default=OperationStatus.PENDING, db_index=True
    )
    qty_planned = models.PositiveIntegerField()
    qty_done = models.PositiveIntegerField(default=0)
    qty_scrap = models.PositiveIntegerField(default=0)
    seconds_spent = models.PositiveIntegerField(default=0)  # worker-seconds of closed time logs (design D1)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["work_order_id", "sequence", "id"]
        constraints = [
            models.UniqueConstraint(fields=["work_order", "workstation"], name="operation_unique_station")
        ]

    def __str__(self):
        return f"{self.work_order} · {self.workstation}"

    @property
    def qty_left(self) -> int:
        return max(self.qty_planned - self.qty_done - self.qty_scrap, 0)


class OperationItem(models.Model):
    """One item's count on one bosqich (design D3). The bosqich's own counts are their sums."""

    operation = models.ForeignKey(Operation, on_delete=models.CASCADE, related_name="item_counts")
    item = models.ForeignKey(WorkOrderItem, on_delete=models.CASCADE, related_name="+")
    qty_done = models.PositiveIntegerField(default=0)
    qty_scrap = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["operation_id", "item__no"]
        constraints = [
            models.UniqueConstraint(fields=["operation", "item"], name="operationitem_unique_item")
        ]

    def __str__(self):
        return f"{self.operation_id} · {self.item_id}"

    @property
    def qty_left(self) -> int:
        return max(self.item.qty - self.qty_done - self.qty_scrap, 0)


class PauseReason(models.TextChoices):
    BREAK = "break", "Tanaffus"
    MATERIAL = "material", "Material yo'q"
    MACHINE = "machine", "Uskuna buzildi"
    OTHER = "other", "Boshqa"


class TimeLog(models.Model):
    """One worker's stretch on a bosqich: Boshlash opens it, To'xtatish / Tugatish closes it with
    the counts."""

    operation = models.ForeignKey(Operation, on_delete=models.CASCADE, related_name="logs")
    employee = models.ForeignKey("employees.Employee", on_delete=models.PROTECT, related_name="time_logs")
    started_at = models.DateTimeField()
    ended_at = models.DateTimeField(null=True, blank=True, db_index=True)
    qty_done = models.PositiveIntegerField(default=0)
    qty_scrap = models.PositiveIntegerField(default=0)
    pause_reason = models.CharField(max_length=20, choices=PauseReason.choices, blank=True, default="")
    note = models.CharField(max_length=200, blank=True, default="")
    items = models.JSONField(
        default=list, blank=True
    )  # [{"item": id, "qty_done": n, "qty_scrap": n}] of the press

    class Meta:
        ordering = ["-started_at", "-id"]
        constraints = [
            # a worker is on one job at a time (design D5)
            models.UniqueConstraint(
                fields=["employee"],
                condition=models.Q(ended_at__isnull=True),
                name="timelog_one_open_per_employee",
            ),
        ]

    def __str__(self):
        return f"{self.employee_id} @ {self.operation_id}"


class CheckKind(models.TextChoices):
    CHECK = "check", "Ha / yo'q"
    MEASURE = "measure", "O'lchov"


class CheckResult(models.TextChoices):
    OPEN = "", "Tekshirilmagan"
    PASS = "pass", "Yaxshi"
    FAIL = "fail", "Nosoz"


class QualityCheckTemplate(models.Model):
    """One line of an Uchastka's Sifat nazorati checklist (add-shop-floor-stages D3): copied into every
    bosqich of the Uchastka when a naryad opens."""

    workstation = models.ForeignKey(Workstation, on_delete=models.CASCADE, related_name="check_templates")
    title = models.CharField("Tekshiruv", max_length=200)
    kind = models.CharField(max_length=10, choices=CheckKind.choices, default=CheckKind.CHECK)
    unit = models.CharField(max_length=20, blank=True, default="")
    min_value = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    max_value = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    required = models.BooleanField(default=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["workstation_id", "sort_order", "id"]

    def __str__(self):
        return self.title


class QualityCheck(models.Model):
    """A bosqich's copy of a template (or a one-off check) and its result: who, when, value, note."""

    operation = models.ForeignKey(Operation, on_delete=models.CASCADE, related_name="checks")
    template = models.ForeignKey(
        QualityCheckTemplate, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    title = models.CharField(max_length=200)
    kind = models.CharField(max_length=10, choices=CheckKind.choices, default=CheckKind.CHECK)
    unit = models.CharField(max_length=20, blank=True, default="")
    min_value = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    max_value = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    required = models.BooleanField(default=True)
    sort_order = models.PositiveSmallIntegerField(default=0)
    result = models.CharField(
        max_length=10, choices=CheckResult.choices, blank=True, default="", db_index=True
    )
    value = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    note = models.CharField(max_length=300, blank=True, default="")
    checked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    checked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["operation_id", "sort_order", "id"]

    def __str__(self):
        return f"{self.operation_id} · {self.title}"
