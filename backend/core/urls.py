from django.urls import path
from .views import health
from .identity import CurrentUserView
from .organizations import MyOrganizationsView
from .platform_pilot import PlatformPilotOverviewView
from .tenant_data import (ProjectsView, ApplicationsView, IncidentsView, ServiceRequestsView, TasksView, CRMContactsView, MonitoringEventsView, MaintenancePlansView)

urlpatterns = [
    path("health/", health, name="api-health"),
    path("me/", CurrentUserView.as_view(), name="api-current-user"),
    path("organizations/", MyOrganizationsView.as_view(), name="api-my-organizations"),
    path("projects/", ProjectsView.as_view(), name="api-projects"),
    path("applications/", ApplicationsView.as_view(), name="api-applications"),
    path("incidents/", IncidentsView.as_view(), name="api-incidents"),
    path("service-requests/", ServiceRequestsView.as_view(), name="api-service-requests"),
    path("tasks/", TasksView.as_view(), name="api-tasks"),
    path("crm/contacts/", CRMContactsView.as_view(), name="api-crm-contacts"),
    path("monitoring/events/", MonitoringEventsView.as_view(), name="api-monitoring-events"),
    path("maintenance/plans/", MaintenancePlansView.as_view(), name="api-maintenance-plans"),
    path("platform/pilot/overview/", PlatformPilotOverviewView.as_view(), name="api-platform-pilot-overview"),
]
