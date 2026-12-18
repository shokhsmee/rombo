"""Ish doskasi API (add-shop-floor). Board and buttons need the company switch on (design D1);
Uchastkalar can be set up before it is."""

from rest_framework import mixins, viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.response import Response

from apps.access.permissions import PagePermission, page_required
from apps.access.registry import Action, Pages
from apps.core.views import ServiceModelViewSet
from apps.production import selectors, services
from apps.production.models import Operation, WorkOrder, Workstation
from apps.production.serializers import (
    CandidateSerializer,
    FinishSerializer,
    OperationSerializer,
    PauseSerializer,
    WorkOrderSerializer,
    WorkstationSerializer,
)

OFF = "Ish doskasi o'chirilgan — Sozlamalar → Kompaniya"


class ShopFloorEnabled(BasePermission):
    message = OFF

    def has_permission(self, request, view):
        return services.enabled()


@api_view(["GET"])
@permission_classes([IsAuthenticated, page_required(Pages.SHOP_FLOOR), ShopFloorEnabled])
def board_view(request):
    """The tablet's one read: Uchastkalar, the worker's running jobs, the chosen Uchastka's queue, and the
    live naryadlar for the master's overview."""
    raw = request.query_params.get("workstation") or ""
    ws = int(raw) if raw.isdigit() else None
    data = selectors.board(worker=services.worker_of(request.user), workstation_id=ws)
    data["orders"] = selectors.overview()
    return Response(data)


class WorkstationViewSet(ServiceModelViewSet):
    """Changing the line is the master's: create / update need `shop_floor` create, not the
    worker's update."""

    page_key = Pages.SHOP_FLOOR
    serializer_class = WorkstationSerializer
    queryset = Workstation.objects.all()
    pagination_class = None
    http_method_names = ["get", "post", "patch", "delete"]
    permission_action_map = {"partial_update": Action.CREATE, "update": Action.CREATE}

    service_create = services.workstation_create
    service_update = services.workstation_update
    service_delete = services.workstation_delete


class WorkOrderViewSet(ServiceModelViewSet):
    page_key = Pages.SHOP_FLOOR
    permission_classes = [*ServiceModelViewSet.permission_classes, ShopFloorEnabled]
    serializer_class = WorkOrderSerializer
    http_method_names = ["get", "post", "delete"]
    filterset_fields = ["status", "project"]
    search_fields = ["code", "project__code", "project__name"]
    ordering = ["-id"]

    service_create = services.work_order_create
    service_delete = services.work_order_cancel

    def get_queryset(self):
        return WorkOrder.objects.select_related("project").prefetch_related("operations__workstation")

    @action(detail=False, methods=["get"])
    def candidates(self, request):
        return Response(CandidateSerializer(selectors.candidates(), many=True).data)


class OperationViewSet(mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Boshlash / To'xtatish / Tugatish: the worker's presses (`shop_floor` update)."""

    page_key = Pages.SHOP_FLOOR
    permission_classes = [IsAuthenticated, PagePermission, ShopFloorEnabled]
    serializer_class = OperationSerializer
    queryset = Operation.objects.select_related("workstation")
    permission_action_map = {"start": Action.UPDATE, "pause": Action.UPDATE, "finish": Action.UPDATE}

    def _done(self, op):
        return Response(OperationSerializer(self.get_queryset().get(pk=op.pk)).data)

    @action(detail=True, methods=["post"])
    def start(self, request, pk=None):
        return self._done(services.operation_start(self.get_object(), actor=request.user))

    @action(detail=True, methods=["post"])
    def pause(self, request, pk=None):
        s = PauseSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        return self._done(services.operation_pause(self.get_object(), actor=request.user, **s.validated_data))

    @action(detail=True, methods=["post"])
    def finish(self, request, pk=None):
        s = FinishSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        return self._done(
            services.operation_finish(self.get_object(), actor=request.user, **s.validated_data)
        )
