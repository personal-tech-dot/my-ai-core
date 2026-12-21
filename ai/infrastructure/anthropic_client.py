"""Minimal client for Anthropic's Messages API."""
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

MAX_TOOL_CALLS = 4


class AnthropicAPIError(RuntimeError):
    """Raised when an Anthropic request cannot be completed."""


def _send_messages(payload, api_key):
    request = Request(
        "https://api.anthropic.com/v1/messages",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "content-type": "application/json",
            "anthropic-version": "2023-06-01",
            "x-api-key": api_key,
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=45) as response:
            data = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        try:
            error_data = json.loads(exc.read().decode("utf-8"))
            error = error_data.get("error", {})
            detail = error.get("message", str(exc)) if isinstance(error, dict) else str(error)
        except (json.JSONDecodeError, UnicodeDecodeError):
            detail = str(exc)
        raise AnthropicAPIError(f"Anthropic API returned HTTP {exc.code}: {detail}") from exc
    except (URLError, TimeoutError) as exc:
        raise AnthropicAPIError(f"Could not reach Anthropic API: {exc}") from exc
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise AnthropicAPIError("Anthropic API returned an invalid response.") from exc

    return data


def generate_response(prompt, system, tools=None, tool_executor=None):
    api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not api_key:
        raise AnthropicAPIError(
            "Set ANTHROPIC_API_KEY in the worker environment (use a GitHub Actions "
            "repository secret for hosted runs)."
        )

    model = os.environ.get("ANTHROPIC_MODEL", "").strip() or "claude-sonnet-4-5-20250929"
    messages = [{"role": "user", "content": str(prompt)}]
    used_tools = []

    for _ in range(MAX_TOOL_CALLS + 1):
        payload = {
            "model": model,
            "max_tokens": 1024,
            "system": system,
            "messages": messages,
        }
        if tools:
            payload["tools"] = tools

        data = _send_messages(payload, api_key)
        content = data.get("content", [])
        tool_calls = [block for block in content if block.get("type") == "tool_use"]

        if not tool_calls:
            text = "\n".join(
                block["text"]
                for block in content
                if block.get("type") == "text" and isinstance(block.get("text"), str)
            ).strip()
            if not text:
                raise AnthropicAPIError("Anthropic API returned no text content.")
            return {"text": text, "tool_used": used_tools or None}

        if not callable(tool_executor):
            raise AnthropicAPIError("Anthropic requested a tool, but no tool executor is configured.")
        if len(used_tools) + len(tool_calls) > MAX_TOOL_CALLS:
            raise AnthropicAPIError("Anthropic exceeded the maximum number of tool calls.")

        messages.append({"role": "assistant", "content": content})
        results = []
        for call in tool_calls:
            name = call.get("name", "")
            try:
                result = tool_executor(name, call.get("input", {}))
                is_error = False
            except (KeyError, TypeError, ValueError, SyntaxError,
                    ZeroDivisionError, OverflowError) as exc:
                result = {"error": str(exc)}
                is_error = True
            used_tools.append(name)
            results.append({
                "type": "tool_result",
                "tool_use_id": call["id"],
                "content": json.dumps(result, ensure_ascii=False),
                "is_error": is_error,
            })
        messages.append({"role": "user", "content": results})

    raise AnthropicAPIError("Anthropic exceeded the maximum number of tool-call rounds.")


def generate_text(prompt, system):
    return generate_response(prompt, system)["text"]
