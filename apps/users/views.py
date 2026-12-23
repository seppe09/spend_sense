from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from apps.finance.ratelimit import get_client_ip, is_rate_limited

from .forms import SignUpForm


class RateLimitedLoginView(LoginView):
    def post(self, request, *args, **kwargs):
        ip = get_client_ip(request)
        if is_rate_limited("login", ip, limit=15, window_seconds=600):
            return HttpResponse(
                "Too many login attempts. Please wait a few minutes and try again.",
                status=429,
            )
        return super().post(request, *args, **kwargs)


@require_http_methods(["GET", "POST"])
def signup(request):
    if request.user.is_authenticated:
        return redirect("finance:receipt_list")

    if request.method == "POST":
        ip = get_client_ip(request)
        if is_rate_limited("signup", ip, limit=10, window_seconds=3600):
            return HttpResponse(
                "Too many signup attempts. Please try again later.",
                status=429,
            )
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Welcome to Spend Sense, {user.username}!")
            return redirect("finance:receipt_list")
    else:
        form = SignUpForm()

    return render(request, "registration/signup.html", {"form": form})
