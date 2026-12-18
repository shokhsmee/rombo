from django.urls import path
from rest_framework.routers import SimpleRouter

from apps.konstruktor.views import (
    ConstructionViewSet,
    OffcutViewSet,
    ProfileSystemViewSet,
    fill_calc_view,
    offcut_release_view,
    offcut_reserve_view,
    offcuts_keep_view,
    project_drawing_view,
    project_summary_view,
)

router = SimpleRouter()
router.register("systems", ProfileSystemViewSet, basename="profile-system")
router.register("constructions", ConstructionViewSet, basename="construction")
router.register("offcuts", OffcutViewSet, basename="offcut")

urlpatterns = [
    path("projects/<int:pk>/summary/", project_summary_view, name="konstruktor-project-summary"),
    path("projects/<int:pk>/drawing/", project_drawing_view, name="konstruktor-project-drawing"),
    path("projects/<int:pk>/fill-calc/", fill_calc_view, name="konstruktor-fill-calc"),
    path("projects/<int:pk>/offcuts/keep/", offcuts_keep_view, name="konstruktor-offcuts-keep"),
    path("projects/<int:pk>/offcuts/<int:oid>/reserve/", offcut_reserve_view,
         name="konstruktor-offcut-reserve"),
    path("projects/<int:pk>/offcuts/<int:oid>/release/", offcut_release_view,
         name="konstruktor-offcut-release"),
    *router.urls,
]
