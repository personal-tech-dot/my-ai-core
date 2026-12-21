"""Minimal client for Anthropic's Messages API."""
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class AnthropicAPIError(RuntimeError):
    """Raised when an Anthropic request cannot be completed."""


def generate_text(prompt, system):
    api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not api_key:
        raise AnthropicAPIError(
            "Set ANTHROPIC_API_KEY in the worker environment (use a GitHub Actions "
            "repository secret for hosted runs)."
        )

    model = os.environ.get("ANTHROPIC_MODEL", "").strip() or "claude-sonnet-4-5-20250929"
    payload = {
        "model": model,
        "max_tokens": 1024,
        "system": system,
        "messages": [{"role": "user", "content": str(prompt)}],
    }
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

    text = "\n".join(
        block["text"]
        for block in data.get("content", [])
        if block.get("type") == "text" and isinstance(block.get("text"), str)
    ).strip()
    if not text:
        raise AnthropicAPIError("Anthropic API returned no text content.")
    return text
