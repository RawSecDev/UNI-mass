from rest_framework_simplejwt.authentication import JWTAuthentication


class CookieJWTAuthentication(JWTAuthentication):
    """Accept the JWT from the Authorization header OR the unimass_access cookie."""

    def authenticate(self, request):
        header = self.get_header(request)
        raw = self.get_raw_token(header) if header is not None else None
        if raw is None:
            raw = request.COOKIES.get("unimass_access")
        if raw is None:
            return None
        validated = self.get_validated_token(raw)
        return self.get_user(validated), validated
