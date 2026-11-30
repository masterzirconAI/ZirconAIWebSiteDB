from django.urls import path
from .views import health
from .identity import CurrentUserView
from .tenant_api import OrganizationListView, OrganizationResourcesView

urlpatterns = [
    path("health/", health, name="api-health"),
    path("me/", CurrentUserView.as_view(), name="api-current-user"),
    path("organizations/", OrganizationListView.as_view(), name="api-organizations"),
    path("organizations/<uuid:organization_id>/<str:resource>/",
         OrganizationResourcesView.as_view(), name="api-organization-resources"),
]
