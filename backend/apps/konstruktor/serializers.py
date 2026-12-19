from rest_framework import serializers

from apps.konstruktor.engine import EQUALISE_BY
from apps.konstruktor.models import (
    Construction,
    Offcut,
    OffcutStatus,
    ProfileSystem,
    ProfileSystemItem,
    Role,
    role_unit,
)
from apps.pricing.models import PriceList, PriceListItem
from apps.projects.models import Project
from apps.references.models import RefItem, RefKind
from apps.references.serializers import RefShortSerializer

MM = dict(max_digits=7, decimal_places=1, min_value=0)


class SystemItemSerializer(serializers.ModelSerializer):
    price_list_item = serializers.PrimaryKeyRelatedField(queryset=PriceListItem.objects.all())
    name = serializers.CharField(source="price_list_item.name", read_only=True)
    unit = serializers.CharField(source="price_list_item.unit", read_only=True)
    price = serializers.DecimalField(source="price_list_item.price", max_digits=14, decimal_places=2, read_only=True)
    role_unit = serializers.SerializerMethodField()

    class Meta:
        model = ProfileSystemItem
        fields = ["id", "role", "price_list_item", "factor", "round_up", "name", "unit", "price", "role_unit"]
        extra_kwargs = {"factor": {"min_value": 0}}

    def get_role_unit(self, obj) -> str:
        return role_unit(obj.role)


class SystemListSerializer(serializers.ModelSerializer):
    price_list = serializers.SerializerMethodField()
    product_type = RefShortSerializer(read_only=True)
    constructions_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = ProfileSystem
        fields = ["id", "name", "price_list", "product_type", "bar_length_mm", "is_active", "needs_check",
                  "constructions_count"]

    def get_price_list(self, obj) -> dict:
        return {"id": obj.price_list_id, "name": obj.price_list.name, "currency": obj.price_list.currency}


class SystemSerializer(SystemListSerializer):
    price_list_id = serializers.PrimaryKeyRelatedField(source="price_list", queryset=PriceList.objects.all())
    product_type_id = serializers.PrimaryKeyRelatedField(
        source="product_type", queryset=RefItem.objects.filter(kind=RefKind.PRODUCT_TYPE), allow_null=True,
        required=False)
    default_glass_id = serializers.PrimaryKeyRelatedField(source="default_glass", queryset=PriceListItem.objects.all(),
                                                          allow_null=True, required=False)
    items = SystemItemSerializer(many=True, required=False)

    class Meta(SystemListSerializer.Meta):
        fields = [*SystemListSerializer.Meta.fields, "price_list_id", "product_type_id", "kerf_mm", "trim_mm",
                  "frame_width", "mullion_width", "sash_width", "weld_allowance", "mullion_allowance", "sash_overlap",
                  "glass_deduction_fixed", "glass_deduction_sash", "bead_allowance", "slide_overlap", "shtulp_gap",
                  "shtulp_deduction", "sash_min_width", "sash_max_width", "sash_min_height", "sash_max_height", "junk_pct",
                  "reinforcement_deduction", "sill_overhang", "default_glass_id", "offcuts_enabled", "offcut_min_mm",
                  "notes", "items", "updated_at"]
        extra_kwargs = {f: {"min_value": 0} for f in (
            "kerf_mm", "trim_mm", "frame_width", "mullion_width", "sash_width", "weld_allowance", "mullion_allowance",
            "sash_overlap", "glass_deduction_fixed", "glass_deduction_sash", "bead_allowance",
            "slide_overlap", "shtulp_gap", "shtulp_deduction", "sash_min_width", "sash_max_width", "sash_min_height",
            "sash_max_height", "junk_pct", "reinforcement_deduction", "sill_overhang")}


class ConstructionSerializer(serializers.ModelSerializer):
    project_id = serializers.PrimaryKeyRelatedField(source="project", queryset=Project.objects.all())
    system_id = serializers.PrimaryKeyRelatedField(source="system", queryset=ProfileSystem.objects.all())
    product_type_id = serializers.PrimaryKeyRelatedField(
        source="product_type", queryset=RefItem.objects.filter(kind=RefKind.PRODUCT_TYPE), allow_null=True,
        required=False)
    project = serializers.SerializerMethodField()
    system = serializers.SerializerMethodField()
    product_type = RefShortSerializer(read_only=True)
    count = serializers.IntegerField(min_value=1, max_value=999, required=False)
    design = serializers.JSONField()

    class Meta:
        model = Construction
        fields = ["id", "code", "project_id", "project", "system_id", "system", "product_type_id", "product_type",
                  "name", "sort_order", "count", "design", "result", "area_m2", "size_label", "notes", "updated_at"]
        read_only_fields = ["code", "result", "area_m2", "size_label"]

    def get_project(self, obj) -> dict:
        """The Loyiha the drawing belongs to, for the drawings list (add-drawings-menu)."""
        p = obj.project
        return {"id": p.pk, "code": p.code, "name": p.name, "status": p.status,
                "client": {"id": p.client_id, "name": p.client.name}}

    def get_system(self, obj) -> dict:
        return {"id": obj.system_id, "name": obj.system.name, "price_list_id": obj.system.price_list_id}


class PreviewSerializer(serializers.Serializer):
    system_id = serializers.PrimaryKeyRelatedField(source="system", queryset=ProfileSystem.objects.all())
    design = serializers.JSONField()
    count = serializers.IntegerField(min_value=1, max_value=999, default=1)


class EqualiseSerializer(serializers.Serializer):
    system_id = serializers.PrimaryKeyRelatedField(source="system", queryset=ProfileSystem.objects.all())
    design = serializers.JSONField()
    path = serializers.CharField(max_length=200)
    by = serializers.ChoiceField(choices=EQUALISE_BY)


def role_choices() -> list[dict]:
    return [{"value": r.value, "label": r.label, "unit": role_unit(r.value)} for r in Role]


class OffcutSerializer(serializers.ModelSerializer):
    item_id = serializers.PrimaryKeyRelatedField(source="item", queryset=PriceListItem.objects.all())
    item_name = serializers.CharField(source="item.name", read_only=True)
    name = serializers.CharField(max_length=200, required=False, allow_blank=True)
    length_mm = serializers.DecimalField(max_digits=7, decimal_places=1, min_value=1)
    status = serializers.ChoiceField(choices=OffcutStatus.choices, read_only=True)
    source_project = serializers.SerializerMethodField()
    reserved_for = serializers.SerializerMethodField()

    class Meta:
        model = Offcut
        fields = ["id", "code", "item_id", "item_name", "name", "length_mm", "status", "source_project",
                  "reserved_for", "written_off_at", "notes", "created_at", "updated_at"]
        read_only_fields = ["written_off_at"]

    @staticmethod
    def _project(p) -> dict | None:
        return {"id": p.pk, "code": p.code, "name": p.name} if p is not None else None

    def get_source_project(self, obj) -> dict | None:
        return self._project(obj.source_project)

    def get_reserved_for(self, obj) -> dict | None:
        return self._project(obj.reserved_for)


class SystemCopySerializer(serializers.Serializer):
    price_list_id = serializers.PrimaryKeyRelatedField(source="price_list", queryset=PriceList.objects.all())
    name = serializers.CharField(min_length=2, max_length=150)


class VariantLineSerializer(serializers.Serializer):
    construction_id = serializers.PrimaryKeyRelatedField(source="construction", queryset=Construction.objects.all())
    system_id = serializers.PrimaryKeyRelatedField(source="system", queryset=ProfileSystem.objects.all())


class VariantSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    lines = VariantLineSerializer(many=True, required=False, max_length=500)


class KeepRowSerializer(serializers.Serializer):
    item = serializers.IntegerField()
    length_mm = serializers.IntegerField(min_value=1)
    qty = serializers.IntegerField(min_value=1, max_value=999)
    name = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")


class KeepSerializer(serializers.Serializer):
    rows = KeepRowSerializer(many=True)
