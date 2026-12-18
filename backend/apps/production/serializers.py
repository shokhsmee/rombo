from rest_framework import serializers

from apps.production.models import Operation, PauseReason, WorkOrder, Workstation, WorkstationFile
from apps.projects.models import Project


class WorkstationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Workstation
        fields = ["id", "name", "sort_order", "is_active", "instructions"]


class WorkstationFileSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkstationFile
        fields = ["id", "name", "size", "created_at"]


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
