from django.urls import path
from rest_framework.routers import SimpleRouter

from apps.production.views import OperationViewSet, WorkOrderViewSet, WorkstationViewSet, board_view

router = SimpleRouter()
router.register("workstations", WorkstationViewSet, basename="workstation")
router.register("work-orders", WorkOrderViewSet, basename="work-order")
router.register("operations", OperationViewSet, basename="operation")

urlpatterns = [
    path("board/", board_view, name="production-board"),
    *router.urls,
]
