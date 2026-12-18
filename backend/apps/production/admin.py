from django.contrib import admin

from apps.production.models import (
    Operation,
    QualityCheck,
    QualityCheckTemplate,
    TimeLog,
    WorkOrder,
    WorkOrderItem,
    Workstation,
    WorkstationFile,
)


@admin.register(Workstation)
class WorkstationAdmin(admin.ModelAdmin):
    list_display = ["name", "sort_order", "is_active", "start_rule"]


class WorkstationFileInline(admin.TabularInline):
    model = WorkstationFile
    extra = 0


class CheckTemplateInline(admin.TabularInline):
    model = QualityCheckTemplate
    extra = 0


WorkstationAdmin.inlines = [WorkstationFileInline, CheckTemplateInline]


class WorkOrderItemInline(admin.TabularInline):
    model = WorkOrderItem
    extra = 0
    raw_id_fields = ["construction"]


class OperationInline(admin.TabularInline):
    model = Operation
    extra = 0


@admin.register(WorkOrder)
class WorkOrderAdmin(admin.ModelAdmin):
    list_display = ["code", "project", "status", "qty"]
    list_filter = ["status"]
    inlines = [WorkOrderItemInline, OperationInline]


admin.site.register(TimeLog)


@admin.register(QualityCheck)
class QualityCheckAdmin(admin.ModelAdmin):
    list_display = ["operation", "title", "kind", "result", "value", "checked_by", "checked_at"]
    list_filter = ["result", "kind"]
