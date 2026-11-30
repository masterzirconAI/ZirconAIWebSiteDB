from django.urls import path
from .views import health
from .identity import CurrentUserView
from .tenant_api import OrganizationResourcesView

urlpatterns = [
    path("health/", health, name="api-health"),
    path("me/", CurrentUserView.as_view(), name="api-current-user"),
    path("organizations/<uuid:organization_id>/<str:resource>/",
         OrganizationResourcesView.as_view(), name="api-organization-resources"),
]
