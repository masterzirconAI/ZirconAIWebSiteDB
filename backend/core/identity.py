from rest_framework.response import Response
from rest_framework.views import APIView


class CurrentUserView(APIView):
    """Return the verified identity from the Supabase access token."""

    def get(self, request):
        return Response({
            "id": request.user.id,
            "email": request.user.email,
            "authenticated": True,
        })
