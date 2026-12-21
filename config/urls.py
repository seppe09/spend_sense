"""URL configuration for spend_sense project."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from apps.users import views as user_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/signup/", user_views.signup, name="signup"),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("apps.finance.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
