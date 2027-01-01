"""Lightweight cache-backed rate limiting helpers."""

import ipaddress

from django.conf import settings
from django.core.cache import cache


def _normalize_ip(raw: str) -> str | None:
    candidate = raw.strip()
    if not candidate:
        return None
    try:
        return str(ipaddress.ip_address(candidate))
    except ValueError:
        return None


def get_client_ip(request) -> str:
    """Return the client IP, honoring X-Forwarded-For only for trusted proxy hops."""
    trusted_proxies = max(0, int(getattr(settings, "TRUSTED_PROXY_COUNT", 0)))
    forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR") or ""
    if trusted_proxies > 0 and forwarded_for:
        parts = [part.strip() for part in forwarded_for.split(",") if part.strip()]
        if len(parts) >= trusted_proxies:
            parsed = _normalize_ip(parts[-trusted_proxies])
            if parsed is not None:
                return parsed
    return (request.META.get("REMOTE_ADDR") or "unknown").strip()


def is_rate_limited(bucket: str, identifier: str | int, *, limit: int, window_seconds: int) -> bool:
    """Increment the counter for (bucket, identifier) and return True if over limit."""
    key = f"rl:{bucket}:{identifier}"
    if cache.add(key, 1, timeout=window_seconds):
        return False
    try:
        count = cache.incr(key)
    except ValueError:
        cache.set(key, 1, timeout=window_seconds)
        return False
    return count > limit
