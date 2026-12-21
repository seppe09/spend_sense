"""Tool-calling budget chat assistant backed by read-only Django ORM tools."""

import json
import logging
from dataclasses import dataclass, field
from typing import Any

from django.utils import timezone

from .agent_tools import TOOL_SCHEMAS, execute_tool_call
from .llm import LLMConfigurationError, LLMRequestError, call_chat_completions

logger = logging.getLogger(__name__)


@dataclass
class AssistantReply:
    answer: str
    tools_used: list[str] = field(default_factory=list)
    error: str | None = None


def run_budget_assistant(
    user,
    question: str,
    *,
    max_iterations: int = 5,
) -> AssistantReply:
    """Answer a user's budget question by letting the LLM invoke read-only ORM tools."""
    today = timezone.localdate()
    currency = getattr(user, "default_currency", "USD") or "USD"
    messages: list[dict[str, Any]] = [
        {
            "role": "system",
            "content": (
                "You are Spend Sense, a helpful personal finance assistant. "
                f"Today's date is {today.isoformat()}. The user's default currency is {currency}. "
                "Always use the provided read-only tools to retrieve real spending and budget "
                "numbers before answering. Never invent amounts, and clearly state the date "
                "range or month your answer covers."
            ),
        },
        {"role": "user", "content": question.strip()},
    ]

    tools_used: list[str] = []

    try:
        for _ in range(max_iterations):
            response = call_chat_completions(
                messages,
                tools=TOOL_SCHEMAS,
                tool_choice="auto",
                temperature=0.0,
            )
            assistant_msg = response["choices"][0]["message"]
            tool_calls = assistant_msg.get("tool_calls") or []

            if not tool_calls:
                answer = (assistant_msg.get("content") or "").strip()
                return AssistantReply(
                    answer=answer or "I couldn't generate an answer from the available data.",
                    tools_used=tools_used,
                )

            messages.append(
                {
                    "role": "assistant",
                    "content": assistant_msg.get("content") or "",
                    "tool_calls": tool_calls,
                }
            )

            for tc in tool_calls:
                fn = tc.get("function") or {}
                fn_name = fn.get("name", "")
                fn_args = fn.get("arguments", "{}")
                result = execute_tool_call(user, fn_name, fn_args)
                tools_used.append(fn_name)
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.get("id", ""),
                        "name": fn_name,
                        "content": json.dumps(result),
                    }
                )

        return AssistantReply(
            answer="I reached the tool-calling step limit before finishing. Please try a more specific question.",
            tools_used=tools_used,
        )
    except LLMConfigurationError as exc:
        return AssistantReply(
            answer="",
            tools_used=tools_used,
            error=str(exc),
        )
    except (LLMRequestError, KeyError, IndexError, TypeError) as exc:
        logger.exception("Budget assistant LLM error for user %s", user.id)
        return AssistantReply(
            answer="",
            tools_used=tools_used,
            error=f"Assistant error: {exc}",
        )
