from rest_framework import serializers

from apps.production.models import (
    CheckKind,
    CheckResult,
    Operation,
    PauseReason,
    QualityCheckTemplate,
    WorkOrder,
    Workstation,
    WorkstationFile,
)
from apps.projects.models import Project

NUM = dict(max_digits=12, decimal_places=3, required=False, allow_null=True, default=None)


class WorkstationFileSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkstationFile
        fields = ["id", "name", "size", "created_at"]


class CheckTemplateSerializer(serializers.ModelSerializer):
    """One line of the Uchastka's checklist (add-shop-floor-stages D3); `id` matches an existing row."""

    id = serializers.IntegerField(required=False)
    kind = serializers.ChoiceField(choices=CheckKind.choices, default=CheckKind.CHECK)
    unit = serializers.CharField(max_length=20, required=False, allow_blank=True, default="")
    min_value = serializers.DecimalField(**NUM)
    max_value = serializers.DecimalField(**NUM)
    required = serializers.BooleanField(default=True)

    class Meta:
        model = QualityCheckTemplate
        fields = ["id", "title", "kind", "unit", "min_value", "max_value", "required"]


class WorkstationSerializer(serializers.ModelSerializer):
    """The Uchastka with its checklist (written with it) and its files (read only; uploaded on `files/`)."""

    checks = CheckTemplateSerializer(many=True, required=False, source="check_templates")
    files = WorkstationFileSerializer(many=True, read_only=True)
    start_rule_label = serializers.CharField(source="get_start_rule_display", read_only=True)

    class Meta:
        model = Workstation
        fields = [
            "id",
            "name",
            "sort_order",
            "is_active",
            "start_rule",
            "start_rule_label",
            "instructions",
            "checks",
            "files",
        ]

    def validate(self, attrs):
        if "check_templates" in attrs:  # the service takes `checks`
            attrs["checks"] = attrs.pop("check_templates")
        return attrs


class ReorderSerializer(serializers.Serializer):
    ids = serializers.ListField(child=serializers.IntegerField(), allow_empty=False)


class CheckRecordSerializer(serializers.Serializer):
    result = serializers.ChoiceField(
        choices=CheckResult.choices, required=False, allow_blank=True, default=None
    )
    value = serializers.DecimalField(**NUM)
    note = serializers.CharField(max_length=300, required=False, allow_blank=True, default="")


class CheckAddSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200)
    kind = serializers.ChoiceField(choices=CheckKind.choices, default=CheckKind.CHECK)
    unit = serializers.CharField(max_length=20, required=False, allow_blank=True, default="")
    min_value = serializers.DecimalField(**NUM)
    max_value = serializers.DecimalField(**NUM)
    required = serializers.BooleanField(default=True)


class UploadSerializer(serializers.Serializer):
    file = serializers.FileField()


class ItemCountSerializer(serializers.Serializer):
    """One naryad item's count in a press (add-shop-floor-timer-items-docs D3)."""

    item = serializers.IntegerField()
    qty_done = serializers.IntegerField(min_value=0, default=0)
    qty_scrap = serializers.IntegerField(min_value=0, default=0)


class OperationSerializer(serializers.ModelSerializer):
    workstation = serializers.CharField(source="workstation.name", read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    qty_left = serializers.IntegerField(read_only=True)

    class Meta:
        model = Operation
        fields = [
            "id",
            "workstation",
            "sequence",
            "status",
            "status_label",
            "qty_planned",
            "qty_done",
            "qty_scrap",
            "qty_left",
            "seconds_spent",
            "started_at",
            "finished_at",
        ]


class WorkOrderSerializer(serializers.ModelSerializer):
    project = serializers.SerializerMethodField()
    project_id = serializers.PrimaryKeyRelatedField(
        source="project", queryset=Project.objects.all(), write_only=True
    )
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    operations = OperationSerializer(many=True, read_only=True)

    class Meta:
        model = WorkOrder
        fields = [
            "id",
            "code",
            "project",
            "project_id",
            "status",
            "status_label",
            "qty",
            "items_text",
            "notes",
            "started_at",
            "finished_at",
            "operations",
            "created_at",
        ]
        read_only_fields = ["code", "status", "qty", "items_text", "started_at", "finished_at", "created_at"]

    def get_project(self, obj) -> dict:
        p = obj.project
        return {"id": p.pk, "code": p.code, "name": p.name, "deadline": p.deadline}


class CandidateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = ["id", "code", "name", "deadline"]


class PauseSerializer(serializers.Serializer):
    qty_done = serializers.IntegerField(min_value=0, default=0)
    qty_scrap = serializers.IntegerField(min_value=0, default=0)
    reason = serializers.ChoiceField(
        choices=PauseReason.choices, required=False, allow_blank=True, default=""
    )
    note = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    items = ItemCountSerializer(many=True, required=False)


class FinishSerializer(serializers.Serializer):
    qty_done = serializers.IntegerField(min_value=0, default=0)
    qty_scrap = serializers.IntegerField(min_value=0, default=0)
    note = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    items = ItemCountSerializer(many=True, required=False)
