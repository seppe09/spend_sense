"""Lightweight cache-backed rate limiting helpers."""

from django.core.cache import cache


def get_client_ip(request) -> str:
    """Return the direct client IP from REMOTE_ADDR."""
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
