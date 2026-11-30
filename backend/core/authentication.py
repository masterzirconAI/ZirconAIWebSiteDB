from dataclasses import dataclass
from functools import lru_cache

import jwt
from django.conf import settings
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed


@dataclass
class SupabasePrincipal:
    id: str
    email: str | None = None
    access_token: str | None = None

    @property
    def pk(self):
        return self.id

    @property
    def is_authenticated(self):
        return True

    @property
    def is_anonymous(self):
        return False

    @property
    def is_active(self):
        return True

    def get_username(self):
        return self.email or self.id


@lru_cache(maxsize=1)
def _jwks_client():
    if not settings.SUPABASE_JWKS_URL:
        raise AuthenticationFailed("Supabase JWT validation is not configured.")
    return jwt.PyJWKClient(settings.SUPABASE_JWKS_URL, cache_keys=True, lifespan=300)


class SupabaseJWTAuthentication(BaseAuthentication):
    def authenticate(self, request):
        parts = get_authorization_header(request).split()
        if not parts:
            return None
        if parts[0].lower() != b"bearer" or len(parts) != 2:
            raise AuthenticationFailed("Invalid Authorization header.")
        if not settings.SUPABASE_JWT_ISSUER:
            raise AuthenticationFailed("Supabase JWT issuer is not configured.")
        try:
            token = parts[1].decode("ascii")
            signing_key = _jwks_client().get_signing_key_from_jwt(token)
            claims = jwt.decode(
                token,
                signing_key.key,
                algorithms=["ES256", "RS256"],
                audience="authenticated",
                issuer=settings.SUPABASE_JWT_ISSUER,
                options={"require": ["exp", "iat", "sub", "iss", "aud"]},
            )
        except (jwt.PyJWTError, UnicodeDecodeError, ValueError) as exc:
            raise AuthenticationFailed("Invalid or expired Supabase access token.") from exc
        except AuthenticationFailed:
            raise
        except Exception as exc:
            raise AuthenticationFailed("Unable to validate Supabase access token.") from exc
        subject = claims.get("sub")
        if not subject:
            raise AuthenticationFailed("Supabase token has no subject.")
        # Authorization roles must come from organization_memberships, never user_metadata.
        return SupabasePrincipal(id=str(subject), email=claims.get("email"), access_token=token), claims

    def authenticate_header(self, request):
        return "Bearer"
