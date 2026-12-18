from django.contrib import admin

from apps.production.models import Operation, TimeLog, WorkOrder, Workstation


@admin.register(Workstation)
class WorkstationAdmin(admin.ModelAdmin):
    list_display = ["name", "sort_order", "is_active"]


class OperationInline(admin.TabularInline):
    model = Operation
    extra = 0


@admin.register(WorkOrder)
class WorkOrderAdmin(admin.ModelAdmin):
    list_display = ["code", "project", "status", "qty"]
    list_filter = ["status"]
    inlines = [OperationInline]


admin.site.register(TimeLog)
