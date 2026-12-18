from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from apps.mcp.urls import endpoint_urls as mcp_endpoint

api_v1 = [
    path("auth/", include("apps.users.urls_auth")),
    path("access/", include("apps.access.urls")),
    path("users/", include("apps.users.urls")),
    path("employees/", include("apps.employees.urls")),
    path("clients/", include("apps.clients.urls")),
    # accounting adds /projects/{id}/invoice/ without projects importing it (ADR 0007): first match wins
    path("projects/", include("apps.accounting.urls_projects")),
    path("projects/", include("apps.projects.urls")),
    path("procurement/", include("apps.procurement.urls")),
    path("accounting/", include("apps.accounting.urls")),
    path("kassa/", include("apps.kassa.urls")),
    path("inventory/", include("apps.inventory.urls")),
    path("mrp/", include("apps.mrp.urls")),
    path("production/", include("apps.production.urls")),
    path("konstruktor/", include("apps.konstruktor.urls")),
    path("maintenance/", include("apps.maintenance.urls")),
    path("dashboard/", include("apps.dashboard.urls")),
    path("crm/", include("apps.crm.urls")),
    path("telephony/", include("apps.crm.urls_telephony")),
    path("telegram/", include("apps.telegram.urls")),
    path("chatter/", include("apps.chatter.urls")),
    path("references/", include("apps.references.urls")),
    path("pricing/", include("apps.pricing.urls")),
    path("company/", include("apps.company.urls")),
    path("specs/", include("apps.specs.urls")),
    path("mcp/", include("apps.mcp.urls")),
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
    path("docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="docs"),
]

urlpatterns = [
    *mcp_endpoint,
    path("admin/", admin.site.urls),
    path("api/v1/", include(api_v1)),
]
