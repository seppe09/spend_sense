"""URL configuration for spend_sense project."""

import logging

from django.contrib import admin
from django.db import connection
from django.http import JsonResponse
from django.urls import include, path

from apps.users import views as user_views

logger = logging.getLogger(__name__)


def healthz(request):
    """Lightweight readiness probe verifying database connectivity."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        logger.exception("Healthcheck database query failed")
        return JsonResponse({"status": "error"}, status=503)
    return JsonResponse({"status": "ok"})


urlpatterns = [
    path("healthz/", healthz, name="healthz"),
    path("admin/", admin.site.urls),
    path("accounts/login/", user_views.RateLimitedLoginView.as_view(), name="login"),
    path("accounts/signup/", user_views.signup, name="signup"),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("apps.finance.urls")),
]
