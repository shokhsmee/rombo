from django.db.models import Count, Q
from django.http import HttpResponse
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.access.permissions import page_required
from apps.access.registry import Action, Pages
from apps.core.views import ServiceModelViewSet
from apps.konstruktor import services, variants
from apps.konstruktor.models import Construction, OffcutStatus, ProfileSystem
from apps.konstruktor.serializers import (
    ConstructionSerializer,
    EqualiseSerializer,
    KeepSerializer,
    OffcutSerializer,
    PreviewSerializer,
    SystemCopySerializer,
    SystemListSerializer,
    SystemSerializer,
    VariantSerializer,
    role_choices,
)
from apps.projects.models import Project


def _any_view(*pages):
    from apps.inventory.views import any_page_view

    return any_page_view(*pages)


class ProfileSystemViewSet(ServiceModelViewSet):
    page_key = Pages.PROFILE_SYSTEMS
    serializer_class = SystemSerializer
    list_serializer_class = SystemListSerializer
    filterset_fields = ["is_active", "price_list"]
    search_fields = ["name"]
    ordering = ["name"]

    service_create = services.system_create
    service_update = services.system_update
    service_delete = services.system_delete
    permission_action_map = {"copy": Action.CREATE}

    def get_permissions(self):
        if self.action in ("list", "retrieve"):  # the construction editor picks a system
            return [IsAuthenticated(), _any_view(Pages.PROFILE_SYSTEMS, Pages.CONSTRUCTIONS)()]
        return super().get_permissions()

    def get_queryset(self):
        return (ProfileSystem.objects.select_related("price_list", "product_type", "default_glass")
                .annotate(constructions_count=Count("constructions", filter=Q(constructions__deleted_at__isnull=True)))
                .prefetch_related("items__price_list_item"))

    @action(detail=False, methods=["get"])
    def roles(self, request):
        return Response(role_choices())

    @action(detail=True, methods=["post"])
    def copy(self, request, pk=None):
        """The same system on another price list; what was guessed and what was not found (design C2)."""
        s = SystemCopySerializer(data=request.data)
        s.is_valid(raise_exception=True)
        r = services.system_copy(self.get_object(), actor=request.user, **s.validated_data)
        return Response({"system": SystemListSerializer(self._reload(r["system"])).data, "guessed": r["guessed"],
                         "missing": r["missing"]}, status=201)


class ConstructionViewSet(ServiceModelViewSet):
    page_key = Pages.CONSTRUCTIONS
    serializer_class = ConstructionSerializer
    filterset_fields = ["project", "system"]
    search_fields = ["code", "name", "project__code", "project__name", "project__client__name"]
    ordering_fields = ["updated_at", "code", "area_m2"]
    ordering = ["project_id", "sort_order", "id"]
    permission_action_map = {"duplicate": Action.CREATE, "preview": Action.VIEW, "equalise": Action.VIEW}

    service_create = services.construction_create
    service_update = services.construction_update
    service_delete = services.construction_delete

    def get_queryset(self):
        return Construction.objects.select_related("system", "product_type", "project__client")

    @action(detail=True, methods=["post"])
    def duplicate(self, request, pk=None):
        c = services.construction_duplicate(self.get_object(), actor=request.user)
        return Response(self.get_serializer(self._reload(c)).data, status=201)

    @action(detail=False, methods=["post"])
    def preview(self, request):
        s = PreviewSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        return Response(services.preview(**s.validated_data))

    @action(detail=False, methods=["post"])
    def equalise(self, request):
        s = EqualiseSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        return Response(services.equalise(**s.validated_data))


def _project(pk) -> Project:
    p = Project.objects.filter(pk=pk).first()
    if p is None:
        raise NotFound("Loyiha topilmadi")
    return p


@api_view(["GET"])
@permission_classes([IsAuthenticated, page_required(Pages.CONSTRUCTIONS)])
def project_summary_view(request, pk):
    return Response(services.project_summary(_project(pk)))


@api_view(["GET"])
@permission_classes([IsAuthenticated, page_required(Pages.CONSTRUCTIONS)])
def project_drawing_view(request, pk):
    """The drawing PDF of the Loyiha, or of one construction (?construction=<id>); ?dims=all|overall|none."""
    cid = request.query_params.get("construction")
    if cid is not None and not cid.isdecimal():
        raise NotFound("Konstruksiya topilmadi")
    name, pdf = services.drawing_pdf(_project(pk), construction_id=int(cid) if cid else None,
                                     dims=request.query_params.get("dims") or "all")
    resp = HttpResponse(pdf, content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="{name}"'
    return resp


@api_view(["POST"])
@permission_classes([IsAuthenticated, page_required(Pages.CONSTRUCTIONS),
                     page_required(Pages.PROJECTS, Action.UPDATE)])
def fill_calc_view(request, pk):
    calcs = services.fill_calc(_project(pk), actor=request.user)
    return Response({"calcs": [{"id": c.pk, "title": c.title, "total": str(c.total)} for c in calcs]})


class OffcutViewSet(ServiceModelViewSet):
    """Profil qoldiqlari (add-profile-offcuts): the rack of kept pieces."""

    page_key = Pages.OFFCUTS
    serializer_class = OffcutSerializer
    filterset_fields = ["item"]
    search_fields = ["code", "name", "item__name", "source_project__code", "reserved_for__code"]
    ordering_fields = ["code", "name", "item__name", "length_mm", "created_at"]
    ordering = ["item__name", "-length_mm", "id"]
    permission_action_map = {"write_off": Action.UPDATE, "profiles": Action.VIEW}

    service_create = services.offcut_create
    service_update = services.offcut_update
    service_delete = services.offcut_delete

    def get_queryset(self):
        qs = services.offcuts_qs()
        status = self.request.query_params.get("status")
        if status:
            wanted = [s for s in status.split(",") if s in OffcutStatus.values]
            qs = qs.filter(status__in=wanted)
        return qs

    @action(detail=False, methods=["get"])
    def profiles(self, request):
        """Profiles a piece may be added for: price-list items cut from bars in some profile system."""
        return Response(services.offcut_profiles())

    @action(detail=True, methods=["post"], url_path="write-off")
    def write_off(self, request, pk=None):
        o = services.offcut_write_off(self.get_object(), actor=request.user)
        return Response(self.get_serializer(self._reload(o)).data)


def _offcut_out(o) -> dict:
    return OffcutSerializer(services.offcuts_qs().get(pk=o.pk)).data


@api_view(["POST"])
@permission_classes([IsAuthenticated, page_required(Pages.CONSTRUCTIONS),
                     page_required(Pages.OFFCUTS, Action.CREATE)])
def offcuts_keep_view(request, pk):
    s = KeepSerializer(data=request.data)
    s.is_valid(raise_exception=True)
    created = services.offcuts_keep(_project(pk), actor=request.user, rows=s.validated_data["rows"])
    return Response({"created": [_offcut_out(o) for o in created]}, status=201)


@api_view(["POST"])
@permission_classes([IsAuthenticated, page_required(Pages.CONSTRUCTIONS),
                     page_required(Pages.OFFCUTS, Action.UPDATE)])
def offcut_reserve_view(request, pk, oid):
    return Response(_offcut_out(services.offcut_reserve(_project(pk), oid, actor=request.user)))


@api_view(["POST"])
@permission_classes([IsAuthenticated, page_required(Pages.CONSTRUCTIONS),
                     page_required(Pages.OFFCUTS, Action.UPDATE)])
def offcut_release_view(request, pk, oid):
    return Response(_offcut_out(services.offcut_release(_project(pk), oid, actor=request.user)))


# ------------------------------------------------------------------ variants (add-quote-sheet-lines C1)


class VariantsView(APIView):
    """GET: "Hozirgi" and the variants priced now. POST: add one {name?, lines: [{construction_id, system_id}]}."""

    def get_permissions(self):
        need = Action.VIEW if self.request.method == "GET" else Action.UPDATE
        return [IsAuthenticated(), page_required(Pages.CONSTRUCTIONS, need)()]

    def get(self, request, pk):
        return Response(variants.comparison(_project(pk)))

    def post(self, request, pk):
        s = VariantSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        v = variants.variant_create(_project(pk), actor=request.user, name=s.validated_data.get("name", ""),
                                    lines=s.validated_data.get("lines", []))
        return Response({"id": v.pk, **variants.comparison(_project(pk))}, status=201)


class VariantView(VariantsView):
    http_method_names = ["patch", "delete", "options"]

    def patch(self, request, pk, vid):
        s = VariantSerializer(data=request.data, partial=True)
        s.is_valid(raise_exception=True)
        variants.variant_update(_project(pk), vid, actor=request.user, **s.validated_data)
        return Response(variants.comparison(_project(pk)))

    def delete(self, request, pk, vid):
        variants.variant_delete(_project(pk), vid, actor=request.user)
        return Response(status=204)


@api_view(["POST"])
@permission_classes([IsAuthenticated, page_required(Pages.CONSTRUCTIONS, Action.UPDATE),
                     page_required(Pages.PROJECTS, Action.UPDATE)])
def variant_choose_view(request, pk, vid):
    r = variants.variant_choose(_project(pk), vid, actor=request.user)
    return Response({"chosen_notes": r["notes"], "other_calcs": r["other_calcs"], **variants.comparison(_project(pk))})
