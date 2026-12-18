"""Ish doskasi API (add-shop-floor). Board and buttons need the company switch on (design D1);
Uchastkalar can be set up before it is."""

from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import mixins, viewsets
from rest_framework import status as http
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.exceptions import NotFound
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.response import Response

from apps.access.permissions import PagePermission, page_required
from apps.access.registry import Action, Pages
from apps.core.views import ServiceModelViewSet
from apps.production import selectors, services
from apps.production.models import Operation, QualityCheck, WorkOrder, Workstation, WorkstationFile
from apps.production.serializers import (
    CandidateSerializer,
    CheckAddSerializer,
    CheckRecordSerializer,
    FinishSerializer,
    OperationSerializer,
    PauseSerializer,
    ReorderSerializer,
    UploadSerializer,
    WorkOrderSerializer,
    WorkstationFileSerializer,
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
    queryset = Workstation.objects.prefetch_related("check_templates", "files")
    pagination_class = None
    http_method_names = ["get", "post", "patch", "delete"]
    permission_action_map = {
        "partial_update": Action.CREATE,
        "update": Action.CREATE,
        "files": Action.VIEW,
        "upload_file": Action.CREATE,
        "download_file": Action.VIEW,
        "delete_file": Action.CREATE,
        "reorder": Action.CREATE,
    }
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    service_create = services.workstation_create
    service_update = services.workstation_update
    service_delete = services.workstation_delete

    @action(detail=False, methods=["post"])
    def reorder(self, request):
        """The line order from the settings page (add-shop-floor-stages D4)."""
        s = ReorderSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        services.workstation_reorder(actor=request.user, **s.validated_data)
        return Response(self.get_serializer(self.get_queryset(), many=True).data)

    # instructions: PDF / photos of the Uchastka (add-shop-floor-timer-items-docs D4)
    @action(detail=True, methods=["get"])
    def files(self, request, pk=None):
        return Response(WorkstationFileSerializer(self.get_object().files.all(), many=True).data)

    @files.mapping.post
    def upload_file(self, request, pk=None):
        s = UploadSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        f = services.workstation_file_add(
            self.get_object(), actor=request.user, upload=s.validated_data["file"]
        )
        return Response(WorkstationFileSerializer(f).data, status=http.HTTP_201_CREATED)

    @action(detail=True, methods=["get"], url_path=r"files/(?P<file_id>\d+)")
    def download_file(self, request, pk=None, file_id=None):
        f = get_object_or_404(WorkstationFile, pk=file_id, workstation=self.get_object())
        return FileResponse(f.file.open("rb"), as_attachment=True, filename=f.name)

    @download_file.mapping.delete
    def delete_file(self, request, pk=None, file_id=None):
        f = get_object_or_404(WorkstationFile, pk=file_id, workstation=self.get_object())
        services.workstation_file_delete(f, actor=request.user)
        return Response(status=http.HTTP_204_NO_CONTENT)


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

    # the order's documents on the card: a worker needs only `shop_floor` view
    # (add-shop-floor-timer-items-docs D4)
    @action(detail=True, methods=["get"])
    def docs(self, request, pk=None):
        return Response(selectors.work_order_docs(self.get_object()))

    @action(detail=True, methods=["get"])
    def drawing(self, request, pk=None):
        """The Chizma PDF of the naryad's constructions, or of one item (?item=<id>)."""
        from apps.konstruktor.services import drawing_pdf

        wo = self.get_object()
        cid = None
        raw = request.query_params.get("item")
        if raw:
            it = wo.items.filter(pk=int(raw) if raw.isdecimal() else 0).first()
            if it is None or it.construction_id is None:
                raise NotFound("Bu buyumning chizmasi yo'q")
            cid = it.construction_id
        name, pdf = drawing_pdf(wo.project, construction_id=cid, dims="all")
        resp = HttpResponse(pdf, content_type="application/pdf")
        resp["Content-Disposition"] = f'attachment; filename="{name}"'
        return resp

    @action(detail=True, methods=["get"], url_path=r"files/(?P<file_id>\d+)")
    def project_file(self, request, pk=None, file_id=None):
        f = get_object_or_404(self.get_object().project.files.all(), pk=file_id)
        return FileResponse(f.file.open("rb"), as_attachment=True, filename=f.name)


class OperationViewSet(mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Boshlash / To'xtatish / Tugatish: the worker's presses (`shop_floor` update)."""

    page_key = Pages.SHOP_FLOOR
    permission_classes = [IsAuthenticated, PagePermission, ShopFloorEnabled]
    serializer_class = OperationSerializer
    queryset = Operation.objects.select_related("workstation")
    permission_action_map = {
        "start": Action.UPDATE,
        "pause": Action.UPDATE,
        "finish": Action.UPDATE,
        "add_check": Action.CREATE,
        "record_check": Action.UPDATE,
    }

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

    # Sifat nazorati (add-shop-floor-stages D3): the master adds a one-off check, the worker records one
    @action(detail=True, methods=["post"], url_path="checks")
    def add_check(self, request, pk=None):
        s = CheckAddSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        c = services.quality_check_add(self.get_object(), actor=request.user, **s.validated_data)
        return Response(selectors.check_row(c), status=http.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path=r"checks/(?P<check_id>\d+)")
    def record_check(self, request, pk=None, check_id=None):
        c = get_object_or_404(QualityCheck, pk=check_id, operation=self.get_object())
        s = CheckRecordSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        c = services.quality_check_record(c, actor=request.user, **s.validated_data)
        return Response(selectors.check_row(QualityCheck.objects.select_related("checked_by").get(pk=c.pk)))
