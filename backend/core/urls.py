from django.urls import path
from .views import health
from .identity import CurrentUserView
from .tenant_api import MonitoringEventIngestionView, OrganizationListView, OrganizationResourcesView
from .victor import VictorChatView

urlpatterns = [
    path("health/", health, name="api-health"),
    path("me/", CurrentUserView.as_view(), name="api-current-user"),
    path("organizations/", OrganizationListView.as_view(), name="api-organizations"),
    path("monitoring/ingest/", MonitoringEventIngestionView.as_view(), name="api-monitoring-ingest"),
    path("organizations/<uuid:organization_id>/victor/chat/", VictorChatView.as_view(), name="api-victor-chat"),
    path("organizations/<uuid:organization_id>/<str:resource>/",
         OrganizationResourcesView.as_view(), name="api-organization-resources"),
]
