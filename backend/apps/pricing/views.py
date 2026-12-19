from django.db.models import Count
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.access.registry import Action, Pages
from apps.core.tabular import Bulk, Col, TabularMixin
from apps.core.views import ServiceModelViewSet
from apps.pricing import services
from apps.pricing.models import PriceList
from apps.pricing.serializers import PriceListListSerializer, PriceListSerializer, SheetLoadSerializer


class PriceListViewSet(TabularMixin, ServiceModelViewSet):
    page_key = Pages.PRICING
    serializer_class = PriceListSerializer
    list_serializer_class = PriceListListSerializer
    filterset_fields = ["is_active", "needs_check", "currency", "product_type"]
    search_fields = ["name"]
    ordering_fields = ["name"]
    ordering = ["name"]

    service_create = services.pricelist_create
    service_update = services.pricelist_update
    service_delete = services.pricelist_delete

    excel_name = "narxlar"
    excel_columns = [Col("Nomi", "name", width=36), Col("Valyuta", "currency", width=10),
                     Col("Profil uzunligi, m", "bar_length_m", kind="qty", width=12),
                     Col("Qatorlar", lambda p: p.items.count(), width=10), Col("Faol", "is_active", width=8),
                     Col("Tekshirilmagan", "needs_check", width=14)]
    bulk_actions = [Bulk("delete", "O'chirish", services.pricelist_delete, action=Action.DELETE, danger=True)]

    permission_action_map = {"sheet_read": Action.CREATE, "sheet_load": Action.CREATE}

    @action(detail=False, methods=["post"], url_path="sheet/read", parser_classes=[MultiPartParser, FormParser])
    def sheet_read(self, request):
        """The price blocks of the workshop's .xls/.xlsx (add-quote-sheet-lines C2); saves nothing."""
        return Response({"blocks": services.sheet_read(request.FILES.get("file"))})

    @action(detail=False, methods=["post"], url_path="sheet/load", parser_classes=[MultiPartParser, FormParser])
    def sheet_load(self, request):
        s = SheetLoadSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        lists = services.sheet_load(request.FILES.get("file"), actor=request.user, picks=s.validated_data["picks"])
        rows = self.get_queryset().filter(pk__in=[pl.pk for pl in lists]).order_by("pk")
        return Response({"created": PriceListListSerializer(rows, many=True).data}, status=201)

    def get_permissions(self):
        # sales reads price lists to start a hisob-kitob; only the Narxlar page may change them
        if self.action in ("list", "retrieve"):
            return [IsAuthenticated()]
        return super().get_permissions()

    def get_queryset(self):
        return (PriceList.objects.select_related("product_type")
                .annotate(items_count=Count("items")).prefetch_related("items"))
