import re
from .models import ActivityLog

EXCLUDED_PATHS = [
    re.compile(r"^/static/"),
    re.compile(r"^/media/"),
    re.compile(r"^/favicon.ico$"),
    re.compile(r"^/admin/jsi18n/"),
]

class UserActivityMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        if any(pattern.match(request.path) for pattern in EXCLUDED_PATHS):
            return response

        try:
            user = request.user if request.user.is_authenticated else None
            ActivityLog.objects.create(
                user=user,
                path=request.path,
                method=request.method,
                ip_address=self.get_client_ip(request),
                user_agent=request.META.get("HTTP_USER_AGENT", ""),
                status_code=response.status_code,
            )
        except Exception:

            pass

        return response

    def get_client_ip(self, request):
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            return x_forwarded_for.split(",")[0]
        return request.META.get("REMOTE_ADDR")
