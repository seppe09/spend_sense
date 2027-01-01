"""Lightweight OpenAI-compatible HTTP client with structured JSON outputs."""

import base64
import io
import json
from typing import Any
from urllib import error, parse, request

from django.conf import settings
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel

_FORMAT_TO_MIME = {
    "JPEG": "image/jpeg",
    "PNG": "image/png",
    "WEBP": "image/webp",
    "GIF": "image/gif",
}

MAX_LLM_RESPONSE_BYTES = 2 * 1024 * 1024  # 2 MB
MAX_IMAGE_BYTES = 10 * 1024 * 1024  # 10 MB


class LLMConfigurationError(RuntimeError):
    """Raised when required LLM settings are missing."""


class LLMRequestError(RuntimeError):
    """Raised when an LLM API call fails or returns an invalid payload."""


class TransientLLMError(LLMRequestError):
    """Raised for retryable LLM failures (network errors, HTTP 408/429/5xx)."""


_RETRYABLE_HTTP_STATUSES = {408, 429, 500, 502, 503, 504}


class _NoRedirectHandler(request.HTTPRedirectHandler):
    """Refuse HTTP redirects so Bearer tokens and payloads are never forwarded."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise LLMRequestError(f"LLM API returned unexpected redirect (HTTP {code}).")


_NO_REDIRECT_OPENER = request.build_opener(_NoRedirectHandler())


def _make_strict_schema(model_cls: type[BaseModel]) -> dict[str, Any]:
    """Generate a JSON schema from a Pydantic model suitable for structured outputs."""
    schema = model_cls.model_json_schema()

    def _disallow_extra(node: Any) -> None:
        if isinstance(node, dict):
            if node.get("type") == "object" and "properties" in node:
                node.setdefault("additionalProperties", False)
                node["required"] = list(node["properties"].keys())
            for value in node.values():
                _disallow_extra(value)
        elif isinstance(node, list):
            for item in node:
                _disallow_extra(item)

    _disallow_extra(schema)
    return schema


def call_chat_completions(
    messages: list[dict[str, Any]],
    *,
    response_schema: type[BaseModel] | None = None,
    tools: list[dict[str, Any]] | None = None,
    tool_choice: str | None = None,
    temperature: float = 0.0,
    max_tokens: int | None = 2048,
) -> dict[str, Any]:
    """Send a chat completion request to the configured OpenAI-compatible endpoint."""
    api_key = settings.LLM_API_KEY
    if not api_key:
        raise LLMConfigurationError("LLM_API_KEY is not configured.")

    payload: dict[str, Any] = {
        "model": settings.LLM_MODEL,
        "messages": messages,
        "temperature": temperature,
    }
    if max_tokens is not None:
        payload["max_tokens"] = max_tokens

    if response_schema is not None:
        payload["response_format"] = {
            "type": "json_schema",
            "json_schema": {
                "name": response_schema.__name__,
                "strict": True,
                "schema": _make_strict_schema(response_schema),
            },
        }

    if tools:
        payload["tools"] = tools
        payload["tool_choice"] = tool_choice or "auto"

    url = f"{settings.LLM_BASE_URL}/chat/completions"
    parsed_url = parse.urlparse(url)
    allowed_schemes = ("http", "https") if settings.DEBUG else ("https",)
    if parsed_url.scheme not in allowed_schemes or not parsed_url.netloc:
        scheme_hint = "http:// or https://" if settings.DEBUG else "https://"
        raise LLMConfigurationError(f"LLM_BASE_URL must be a valid {scheme_hint} URL.")

    body = json.dumps(payload).encode("utf-8")
    req = request.Request(
        url,
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with _NO_REDIRECT_OPENER.open(req, timeout=settings.LLM_TIMEOUT_SECONDS) as resp:
            raw_chunk = resp.read(MAX_LLM_RESPONSE_BYTES + 1)
            if len(raw_chunk) > MAX_LLM_RESPONSE_BYTES:
                raise LLMRequestError("LLM API response exceeded maximum allowed size.")
            raw_body = raw_chunk.decode("utf-8")
    except error.HTTPError as exc:
        if exc.code in _RETRYABLE_HTTP_STATUSES:
            raise TransientLLMError(f"LLM API returned HTTP {exc.code}.") from exc
        raise LLMRequestError(f"LLM API returned HTTP {exc.code}.") from exc
    except error.URLError as exc:
        raise TransientLLMError(f"Failed to reach LLM API: {exc.reason}") from exc

    try:
        return json.loads(raw_body)
    except json.JSONDecodeError as exc:
        raise LLMRequestError("LLM API returned non-JSON response.") from exc


def extract_message_content(response_data: dict[str, Any]) -> str:
    """Return the assistant text content from a chat completion response."""
    try:
        content = response_data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMRequestError("Unexpected LLM response shape.") from exc
    if not isinstance(content, str):
        raise LLMRequestError("LLM response content is not a string.")
    return content


def encode_image_as_data_uri(
    image_source: Any,
    filename: str | None = None,
) -> str:
    """Read raw image bytes or a Django FieldFile and encode as a base64 data URI.

    Reading through ``image_source.open("rb")`` avoids touching ``.path``, so
    this works with remote object storage (S3/MinIO) as well as local disk.
    """
    if isinstance(image_source, (bytes, bytearray)):
        raw_bytes = bytes(image_source)
        if len(raw_bytes) > MAX_IMAGE_BYTES:
            raise ValueError("Image exceeds maximum allowed size of 10 MB.")
        guess_name = filename or "image.jpg"
    elif hasattr(image_source, "open"):
        with image_source.open("rb") as fh:
            raw_bytes = fh.read(MAX_IMAGE_BYTES + 1)
        if len(raw_bytes) > MAX_IMAGE_BYTES:
            raise ValueError("Image exceeds maximum allowed size of 10 MB.")
        guess_name = filename or getattr(image_source, "name", "") or "image.jpg"
    else:
        raise TypeError("image_source must be raw bytes or a Django FieldFile.")

    try:
        with Image.open(io.BytesIO(raw_bytes)) as img:
            img_format = (img.format or "").upper()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise ValueError("Image data is invalid or corrupted.") from exc
    mime_type = _FORMAT_TO_MIME.get(img_format)
    if not mime_type:
        raise ValueError(f"Unsupported image format: {img_format or 'unknown'}.")
    encoded = base64.b64encode(raw_bytes).decode("ascii")
    return f"data:{mime_type};base64,{encoded}"
