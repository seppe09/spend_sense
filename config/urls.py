"""URL configuration for spend_sense project."""

from django.contrib import admin
from django.urls import include, path

from apps.users import views as user_views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/login/", user_views.RateLimitedLoginView.as_view(), name="login"),
    path("accounts/signup/", user_views.signup, name="signup"),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("apps.finance.urls")),
]
