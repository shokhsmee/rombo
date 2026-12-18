from django.contrib import admin

from apps.production.models import Operation, TimeLog, WorkOrder, WorkOrderItem, Workstation, WorkstationFile


@admin.register(Workstation)
class WorkstationAdmin(admin.ModelAdmin):
    list_display = ["name", "sort_order", "is_active"]


class WorkstationFileInline(admin.TabularInline):
    model = WorkstationFile
    extra = 0


WorkstationAdmin.inlines = [WorkstationFileInline]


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
