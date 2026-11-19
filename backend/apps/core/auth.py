from rest_framework.authentication import get_authorization_header
from rest_framework_simplejwt.authentication import JWTAuthentication

SAFE_METHODS = ("GET", "HEAD", "OPTIONS")


class CookieJWTAuthentication(JWTAuthentication):
    """Accept the JWT from the Authorization header OR the unimass_access cookie.
    The cookie is a *read* fallback only: for unsafe methods the Bearer header
    is required, so a cross-site POST can't ride the cookie (CSRF)."""

    def authenticate(self, request):
        raw = self.get_raw_token(get_authorization_header(request))
        if raw is None and request.method in SAFE_METHODS:
            raw = request.COOKIES.get("unimass_access")
        if raw is None:
            return None
        validated = self.get_validated_token(raw)
        return self.get_user(validated), validated
