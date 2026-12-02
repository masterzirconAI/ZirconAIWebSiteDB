import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.conf import settings
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from .tenant_api import require_membership


class VictorChatView(APIView):
    """Tenant-scoped Victor chat using a server-configured OpenAI-compatible router."""

    def post(self, request, organization_id):
        require_membership(organization_id, request.user.id)

        messages = request.data.get("messages")
        if not isinstance(messages, list) or not messages or len(messages) > 20:
            raise ValidationError({"messages": "Provide between 1 and 20 conversation messages."})

        normalized = []
        for message in messages:
            if not isinstance(message, dict) or message.get("role") not in {"user", "assistant"}:
                raise ValidationError({"messages": "Each message must have a user or assistant role."})
            content = message.get("content")
            if not isinstance(content, str) or not content.strip() or len(content) > 8000:
                raise ValidationError({"messages": "Each message must contain 1 to 8000 characters."})
            normalized.append({"role": message["role"], "content": content.strip()})

        if normalized[-1]["role"] != "user":
            raise ValidationError({"messages": "The last conversation message must be from the user."})

        base_url = settings.VICTOR_AI_BASE_URL.rstrip("/")
        api_key = settings.VICTOR_AI_API_KEY
        model = settings.VICTOR_AI_MODEL
        if not base_url or not api_key or not model:
            return Response(
                {"detail": "Victor AI is not configured. Set VICTOR_AI_BASE_URL, VICTOR_AI_API_KEY and VICTOR_AI_MODEL on the backend."},
                status=503,
            )

        payload = {
            "model": model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You are Victor, the ZirconAI client-project assistant. "
                        "Answer in the user's language, be precise and action-oriented. "
                        "Help with project delivery, risks, planning, technical analysis and documentation. "
                        "Never claim to have accessed tenant data unless it is explicitly present in this conversation. "
                        "You may propose actions but must never claim to execute them or bypass human approval. "
                        "Do not request passwords, API keys or other secrets."
                    ),
                },
                *normalized,
            ],
            "temperature": 0.2,
        }
        request_body = json.dumps(payload).encode("utf-8")
        upstream_request = Request(
            f"{base_url}/chat/completions",
            data=request_body,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(upstream_request, timeout=45) as upstream:
                result = json.loads(upstream.read(2_000_000).decode("utf-8"))
        except HTTPError as exc:
            # Never return upstream response bodies; they can contain provider diagnostics.
            status = 502 if exc.code >= 500 else 502
            return Response({"detail": "Victor's AI provider rejected or failed the request."}, status=status)
        except (URLError, TimeoutError, OSError, ValueError):
            return Response({"detail": "Victor's AI provider is currently unreachable."}, status=502)

        try:
            answer = result["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            return Response({"detail": "Victor received an invalid response from its AI provider."}, status=502)
        if not isinstance(answer, str) or not answer.strip():
            return Response({"detail": "Victor received an empty response from its AI provider."}, status=502)

        usage = result.get("usage") if isinstance(result, dict) else None
        return Response({
            "message": {"role": "assistant", "content": answer.strip()},
            "model": model,
            "usage": usage if isinstance(usage, dict) else None,
        })
