class ApiSlashMiddleware:
    """Next.js rewrites strip trailing slashes; Django routes need them.
    Re-append internally for /api/ paths (no redirect, POST body preserved)."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path_info.startswith("/api/") and not request.path_info.endswith("/"):
            request.path_info += "/"
        return self.get_response(request)
