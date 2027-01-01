"""Read-only, user-isolated Django ORM aggregation tools for the budget assistant.

Every tool function takes `user` as a server-injected argument that is NEVER
exposed in `TOOL_SCHEMAS`. All queries strictly filter by `user`.
"""

import calendar
import json
import logging
from collections.abc import Callable
from datetime import date
from decimal import Decimal
from typing import Any

from django.db.models import Count, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from .models import Category, Transaction

logger = logging.getLogger(__name__)
MAX_TOOL_ARGS_LENGTH = 16 * 1024  # 16 KB


def _coerce_int(value: Any, *, default: int, name: str) -> int:
    if value is None:
        return default
    if isinstance(value, bool):
        raise ValueError(f"Invalid integer for {name}: boolean is not allowed.")  # noqa: TRY004
    return int(value)


def _parse_optional_date(value: str | None) -> date | None:
    if not value:
        return None
    return date.fromisoformat(value.strip())


def _month_bounds(year: int, month: int) -> tuple[date, date]:
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, 1), date(year, month, last_day)


def get_spending_by_category(
    user,
    start_date: str | None = None,
    end_date: str | None = None,
) -> list[dict[str, Any]]:
    """Aggregate total spending grouped by category for the authenticated user."""
    qs = Transaction.objects.filter(user=user)
    start = _parse_optional_date(start_date)
    end = _parse_optional_date(end_date)
    if start is not None:
        qs = qs.filter(transaction_date__gte=start)
    if end is not None:
        qs = qs.filter(transaction_date__lte=end)

    rows = (
        qs.values("category__name", "currency")
        .annotate(total_spent=Sum("amount"), transaction_count=Count("id"))
        .order_by("currency", "-total_spent")
    )
    return [
        {
            "category": row["category__name"] or "Uncategorized",
            "currency": row["currency"],
            "total_spent": str(
                (row["total_spent"] or Decimal("0.00")).quantize(Decimal("0.01"))
            ),
            "transaction_count": row["transaction_count"],
        }
        for row in rows
    ]


def get_monthly_trend(
    user,
    months: int = 6,
    category_name: str | None = None,
) -> list[dict[str, Any]]:
    """Aggregate monthly spending trend using TruncMonth for the authenticated user."""
    months = max(1, min(_coerce_int(months, default=6, name="months"), 36))
    today = timezone.localdate()
    # Compute first day of the window N months ago (inclusive of current month)
    total_months = today.year * 12 + (today.month - 1) - (months - 1)
    start_year, start_month_idx = divmod(total_months, 12)
    window_start = date(start_year, start_month_idx + 1, 1)

    qs = Transaction.objects.filter(
        user=user,
        transaction_date__gte=window_start,
        transaction_date__lte=today,
    )
    if category_name:
        qs = qs.filter(category__name__iexact=category_name.strip())

    rows = (
        qs.annotate(month=TruncMonth("transaction_date"))
        .values("month", "currency")
        .annotate(total_spent=Sum("amount"), transaction_count=Count("id"))
        .order_by("month", "currency")
    )
    return [
        {
            "month": row["month"].strftime("%Y-%m"),
            "currency": row["currency"],
            "total_spent": str(
                (row["total_spent"] or Decimal("0.00")).quantize(Decimal("0.01"))
            ),
            "transaction_count": row["transaction_count"],
        }
        for row in rows
        if row["month"] is not None
    ]


def get_largest_expenses(
    user,
    limit: int = 5,
    start_date: str | None = None,
    end_date: str | None = None,
    category_name: str | None = None,
) -> list[dict[str, Any]]:
    """Return the user's largest individual transactions within optional filters."""
    limit = max(1, min(_coerce_int(limit, default=5, name="limit"), 25))
    qs = Transaction.objects.filter(user=user).select_related("category")
    start = _parse_optional_date(start_date)
    end = _parse_optional_date(end_date)
    if start is not None:
        qs = qs.filter(transaction_date__gte=start)
    if end is not None:
        qs = qs.filter(transaction_date__lte=end)
    if category_name:
        qs = qs.filter(category__name__iexact=category_name.strip())

    txs = qs.order_by("-amount", "-transaction_date")[:limit]
    return [
        {
            "id": tx.id,
            "date": tx.transaction_date.isoformat(),
            "description": tx.description,
            "amount": str(tx.amount.quantize(Decimal("0.01"))),
            "currency": tx.currency,
            "category": tx.category.name if tx.category else "Uncategorized",
        }
        for tx in txs
    ]


def get_budget_status(
    user,
    year: int | None = None,
    month: int | None = None,
) -> list[dict[str, Any]]:
    """Compare actual monthly spending (in default currency) against each category's monthly budget."""
    today = timezone.localdate()
    target_year = _coerce_int(year, default=today.year, name="year")
    target_month = _coerce_int(month, default=today.month, name="month")
    if not (1970 <= target_year <= 2100):
        raise ValueError(f"Invalid year: {target_year}. Must be between 1970 and 2100.")
    if not (1 <= target_month <= 12):
        raise ValueError(f"Invalid month: {target_month}. Must be between 1 and 12.")

    start, end = _month_bounds(target_year, target_month)
    default_currency = (getattr(user, "default_currency", "USD") or "USD").upper()[:3]

    spent_rows = (
        Transaction.objects.filter(
            user=user,
            transaction_date__gte=start,
            transaction_date__lte=end,
        )
        .values("category_id", "currency")
        .annotate(total_spent=Sum("amount"))
    )
    spent_by_cat_id: dict[int | None, Decimal] = {}
    other_currency_by_cat_id: dict[int | None, dict[str, str]] = {}
    for row in spent_rows:
        amount = (row["total_spent"] or Decimal("0.00")).quantize(Decimal("0.01"))
        cat_id = row["category_id"]
        if row["currency"] == default_currency:
            spent_by_cat_id[cat_id] = amount
        else:
            other_currency_by_cat_id.setdefault(cat_id, {})[row["currency"]] = str(amount)

    results: list[dict[str, Any]] = []
    for cat in Category.objects.filter(user=user).order_by("name"):
        spent = spent_by_cat_id.get(cat.id, Decimal("0.00")).quantize(Decimal("0.01"))
        budget = (
            cat.monthly_budget.quantize(Decimal("0.01"))
            if cat.monthly_budget is not None
            else None
        )
        remaining = (
            (budget - spent).quantize(Decimal("0.01")) if budget is not None else None
        )
        pct_used = (
            float(((spent / budget) * Decimal(100)).quantize(Decimal("0.1")))
            if budget is not None and budget > 0
            else None
        )
        entry: dict[str, Any] = {
            "category": cat.name,
            "month": f"{target_year:04d}-{target_month:02d}",
            "currency": default_currency,
            "spent": str(spent),
            "monthly_budget": str(budget) if budget is not None else None,
            "remaining": str(remaining) if remaining is not None else None,
            "percent_used": pct_used,
            "over_budget": remaining is not None and remaining < 0,
        }
        if cat.id in other_currency_by_cat_id:
            entry["other_currencies_excluded"] = other_currency_by_cat_id[cat.id]
        results.append(entry)

    uncategorized_spent = spent_by_cat_id.get(None, Decimal("0.00")).quantize(
        Decimal("0.01")
    )
    if uncategorized_spent > 0 or None in other_currency_by_cat_id:
        uncat_entry: dict[str, Any] = {
            "category": "Uncategorized",
            "month": f"{target_year:04d}-{target_month:02d}",
            "currency": default_currency,
            "spent": str(uncategorized_spent),
            "monthly_budget": None,
            "remaining": None,
            "percent_used": None,
            "over_budget": False,
        }
        if None in other_currency_by_cat_id:
            uncat_entry["other_currencies_excluded"] = other_currency_by_cat_id[None]
        results.append(uncat_entry)

    return results


TOOL_REGISTRY: dict[str, Callable[..., Any]] = {
    "get_spending_by_category": get_spending_by_category,
    "get_monthly_trend": get_monthly_trend,
    "get_largest_expenses": get_largest_expenses,
    "get_budget_status": get_budget_status,
}

# NOTE: `user` is intentionally omitted from every schema and injected server-side.
TOOL_SCHEMAS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "get_spending_by_category",
            "description": "Get total spending grouped by category for an optional date range.",
            "parameters": {
                "type": "object",
                "properties": {
                    "start_date": {
                        "type": "string",
                        "description": "Optional start date in ISO format (YYYY-MM-DD).",
                    },
                    "end_date": {
                        "type": "string",
                        "description": "Optional end date in ISO format (YYYY-MM-DD).",
                    },
                },
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_monthly_trend",
            "description": "Get monthly spending totals over the past N months, optionally filtered by category name.",
            "parameters": {
                "type": "object",
                "properties": {
                    "months": {
                        "type": "integer",
                        "description": "Number of recent months to include (1-36). Defaults to 6.",
                    },
                    "category_name": {
                        "type": "string",
                        "description": "Optional exact category name to filter by.",
                    },
                },
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_largest_expenses",
            "description": "Get the largest individual expenses with optional date range and category filters.",
            "parameters": {
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of expenses to return (1-25). Defaults to 5.",
                    },
                    "start_date": {
                        "type": "string",
                        "description": "Optional start date in ISO format (YYYY-MM-DD).",
                    },
                    "end_date": {
                        "type": "string",
                        "description": "Optional end date in ISO format (YYYY-MM-DD).",
                    },
                    "category_name": {
                        "type": "string",
                        "description": "Optional exact category name to filter by.",
                    },
                },
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_budget_status",
            "description": "Compare actual spending against each category's monthly budget for a given year and month.",
            "parameters": {
                "type": "object",
                "properties": {
                    "year": {
                        "type": "integer",
                        "description": "Target 4-digit year (defaults to current year).",
                    },
                    "month": {
                        "type": "integer",
                        "description": "Target month number 1-12 (defaults to current month).",
                    },
                },
                "additionalProperties": False,
            },
        },
    },
]

_ALLOWED_TOOL_PARAMS: dict[str, set[str]] = {
    schema["function"]["name"]: set(
        schema["function"]["parameters"].get("properties", {}).keys()
    )
    for schema in TOOL_SCHEMAS
}


def execute_tool_call(user, name: str, raw_arguments: str | dict[str, Any]) -> Any:
    """Safely invoke an allowlisted read-only ORM tool with server-injected `user`."""
    func = TOOL_REGISTRY.get(name)
    if func is None:
        return {"error": f"Unknown tool: {name}"}

    if isinstance(raw_arguments, str):
        if len(raw_arguments) > MAX_TOOL_ARGS_LENGTH:
            return {"error": "Tool arguments exceeded maximum allowed size."}
        try:
            args = json.loads(raw_arguments) if raw_arguments.strip() else {}
        except json.JSONDecodeError as exc:
            return {"error": f"Invalid JSON arguments: {exc}"}
    elif isinstance(raw_arguments, dict):
        args = raw_arguments
    else:
        return {"error": "Tool arguments must be a JSON object."}

    if not isinstance(args, dict):
        return {"error": "Tool arguments must be a JSON object."}

    allowed = _ALLOWED_TOOL_PARAMS[name]
    sanitized = {k: v for k, v in args.items() if k in allowed and v is not None}

    try:
        return func(user=user, **sanitized)
    except ValueError as exc:
        return {"error": str(exc)}
    except Exception:
        logger.exception(
            "Unexpected error executing tool '%s' for user %s", name, user.id
        )
        return {"error": "Unable to complete that data query."}
