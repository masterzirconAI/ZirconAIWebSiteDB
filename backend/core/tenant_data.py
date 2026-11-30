import json
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from rest_framework.exceptions import APIException, AuthenticationFailed, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView


class TenantDataUnavailable(APIException):
    status_code = 503
    default_detail = "Supabase is temporarily unavailable."
    default_code = "supabase_unavailable"


class TenantCollectionView(APIView):
    """Read-only tenant collection proxy. Supabase RLS remains authoritative."""
    table = None

    def get(self, request):
        token = getattr(request.user, "access_token", None)
        if not token:
            raise AuthenticationFailed("A Supabase access token is required.")
        organization_id = request.query_params.get("organization_id", "")
        if not re.fullmatch(r"[0-9a-fA-F-]{36}", organization_id):
            raise ValidationError({"organization_id": "A valid organization UUID is required."})
        if not settings.SUPABASE_URL or not settings.SUPABASE_PUBLISHABLE_KEY:
            raise TenantDataUnavailable("Supabase URL and publishable key are not configured.")

        params = urlencode({
            "select": "*",
            "organization_id": f"eq.{organization_id}",
            "order": "created_at.desc",
            "limit": "100",
        })
        url = f"{settings.SUPABASE_URL}/rest/v1/{self.table}?{params}"
        req = Request(url, headers={
            "apikey": settings.SUPABASE_PUBLISHABLE_KEY,
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        })
        try:
            with urlopen(req, timeout=8) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            if exc.code in (401, 403):
                raise AuthenticationFailed("Supabase rejected the access token.") from exc
            raise TenantDataUnavailable() from exc
        except (URLError, TimeoutError, OSError, ValueError) as exc:
            raise TenantDataUnavailable() from exc

        if not isinstance(payload, list):
            raise TenantDataUnavailable("Unexpected response from Supabase.")
        return Response({"results": payload, "limit": 100})


class ProjectsView(TenantCollectionView):
    table = "projects"


class ApplicationsView(TenantCollectionView):
    table = "applications"


class IncidentsView(TenantCollectionView):
    table = "incidents"


class ServiceRequestsView(TenantCollectionView):
    table = "service_requests"


class TasksView(TenantCollectionView):
    table = "project_tasks"


class CRMContactsView(TenantCollectionView):
    table = "crm_contacts"


class MonitoringEventsView(TenantCollectionView):
    table = "monitoring_events"


class MaintenancePlansView(TenantCollectionView):
    table = "maintenance_plans"
