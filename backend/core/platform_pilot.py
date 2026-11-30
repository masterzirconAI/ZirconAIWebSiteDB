"""Read-only platform Pilot control-center API.

Platform authorization is resolved exclusively from platform_pilots using the
server-side Supabase secret key. User-editable JWT metadata is never trusted.
"""
import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from rest_framework.exceptions import APIException, PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView


class PlatformPilotUnavailable(APIException):
    status_code = 503
    default_detail = "Platform administration is temporarily unavailable."
    default_code = "platform_pilot_unavailable"


def _supabase_get(path):
    if not settings.SUPABASE_URL or not settings.SUPABASE_SECRET_KEY:
        raise PlatformPilotUnavailable("Platform administration is not configured.")
    request = Request(
        f"{settings.SUPABASE_URL}{path}",
        headers={
            "apikey": settings.SUPABASE_SECRET_KEY,
            "Authorization": f"Bearer {settings.SUPABASE_SECRET_KEY}",
            "Accept": "application/json",
        },
    )
    try:
        with urlopen(request, timeout=8) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        if exc.code in (401, 403):
            raise PlatformPilotUnavailable("Platform service credentials were rejected.") from exc
        raise PlatformPilotUnavailable() from exc
    except (URLError, TimeoutError, OSError, ValueError) as exc:
        raise PlatformPilotUnavailable() from exc
    if not isinstance(payload, list):
        raise PlatformPilotUnavailable("Unexpected response from platform database.")
    return payload


def require_platform_pilot(user_id):
    rows = _supabase_get("/rest/v1/platform_pilots?" + urlencode({
        "select": "user_id,enabled",
        "user_id": f"eq.{user_id}",
        "enabled": "eq.true",
        "limit": 1,
    }))
    if not rows:
        raise PermissionDenied("Platform Pilot access is required.")


class PlatformPilotOverviewView(APIView):
    """Return global tenant and audit overview for registered platform Pilots."""

    def get(self, request):
        require_platform_pilot(request.user.id)

        organizations = _supabase_get("/rest/v1/organizations?" + urlencode({
            "select": "id,name,slug,status,created_at",
            "order": "created_at.desc",
            "limit": 200,
        }))
        memberships = _supabase_get("/rest/v1/organization_memberships?" + urlencode({
            "select": "organization_id,user_id,role",
            "limit": 5000,
        }))
        audit_logs = _supabase_get("/rest/v1/audit_logs?" + urlencode({
            "select": "id,organization_id,actor_user_id,action,entity_type,entity_id,created_at",
            "order": "created_at.desc",
            "limit": 50,
        }))

        counts = {}
        for membership in memberships:
            org_id = membership.get("organization_id")
            if org_id:
                counts[org_id] = counts.get(org_id, 0) + 1

        organization_rows = [{
            **organization,
            "member_count": counts.get(organization.get("id"), 0),
        } for organization in organizations]

        return Response({
            "summary": {
                "organizations": len(organizations),
                "active_organizations": sum(1 for org in organizations if org.get("status") == "active"),
                "suspended_organizations": sum(1 for org in organizations if org.get("status") == "suspended"),
                "memberships": len(memberships),
            },
            "organizations": organization_rows,
            "recent_audit": audit_logs,
            "limits": {"organizations": 200, "memberships": 5000, "audit_events": 50},
        })
