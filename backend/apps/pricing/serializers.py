from rest_framework import serializers

from apps.pricing.models import Currency, PriceList, PriceListItem
from apps.references.models import RefItem, RefKind
from apps.references.serializers import RefShortSerializer


class PriceListItemSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(required=False)

    class Meta:
        model = PriceListItem
        fields = ["id", "name", "unit", "price", "is_active"]
        extra_kwargs = {"price": {"min_value": 0}}


class PriceListListSerializer(serializers.ModelSerializer):
    product_type = RefShortSerializer(read_only=True)
    items_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = PriceList
        fields = ["id", "name", "product_type", "bar_length_m", "currency", "is_active", "needs_check", "items_count"]


class PriceListSerializer(PriceListListSerializer):
    product_type_id = serializers.PrimaryKeyRelatedField(
        source="product_type", queryset=RefItem.objects.filter(kind=RefKind.PRODUCT_TYPE), allow_null=True,
        required=False)
    items = PriceListItemSerializer(many=True, required=False)

    class Meta(PriceListListSerializer.Meta):
        fields = [*PriceListListSerializer.Meta.fields, "product_type_id", "notes", "items", "updated_at"]


class SheetPickSerializer(serializers.Serializer):
    key = serializers.CharField(max_length=40)
    name = serializers.CharField(min_length=2, max_length=150)
    currency = serializers.ChoiceField(choices=Currency.choices, required=False)


class SheetLoadSerializer(serializers.Serializer):
    """Multipart: the workbook again and `picks` as a JSON string."""

    picks = serializers.JSONField()

    def validate_picks(self, value):
        s = SheetPickSerializer(data=value, many=True, allow_empty=False, max_length=100)
        s.is_valid(raise_exception=True)
        return s.validated_data
