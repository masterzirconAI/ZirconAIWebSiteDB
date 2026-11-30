import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from rest_framework.exceptions import APIException, AuthenticationFailed
from rest_framework.response import Response
from rest_framework.views import APIView


class SupabaseUnavailable(APIException):
    status_code = 503
    default_detail = "Supabase is temporarily unavailable."
    default_code = "supabase_unavailable"


class MyOrganizationsView(APIView):
    """List only organizations linked to the authenticated Supabase user.

    The caller's verified access token is forwarded to PostgREST so Supabase RLS
    remains the authorization boundary. No service-role key is used here.
    """

    def get(self, request):
        token = getattr(request.user, "access_token", None)
        if not token:
            raise AuthenticationFailed("A Supabase access token is required.")
        if not settings.SUPABASE_URL or not settings.SUPABASE_PUBLISHABLE_KEY:
            raise SupabaseUnavailable("Supabase URL and publishable key are not configured.")

        params = urlencode({
            "select": "organization_id,role,organizations!inner(id,name,slug,status)",
            "user_id": f"eq.{request.user.id}",
        })
        url = f"{settings.SUPABASE_URL}/rest/v1/organization_memberships?{params}"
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
            raise SupabaseUnavailable() from exc
        except (URLError, TimeoutError, OSError, ValueError) as exc:
            raise SupabaseUnavailable() from exc

        if not isinstance(payload, list):
            raise SupabaseUnavailable("Unexpected response from Supabase.")
        return Response({"results": payload})
