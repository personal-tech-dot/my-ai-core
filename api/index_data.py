import json
import re
from datetime import datetime
from pathlib import Path


class IndexDataError(ValueError):
    pass


_ITEM_ID = re.compile(r"[A-Za-z0-9_-]{1,80}\Z")
_CHAT_USERNAME = re.compile(r"@[A-Za-z0-9_]{5,32}\Z")
_CHAT_ID = re.compile(r"-?[0-9]+\Z")
_ITEM_FIELDS = {
    "item_id",
    "title",
    "description",
    "category",
    "file_name",
    "file_type",
    "telegram_chat_id",
    "telegram_message_id",
    "thumbnail",
    "tags",
    "access_granted",
    "status",
    "is_demo",
    "created_at",
}


def _validate_chat_id(value, item_id):
    if value is None:
        return
    if isinstance(value, bool):
        raise IndexDataError(f"Item {item_id} has an invalid Telegram chat ID.")
    if isinstance(value, int):
        valid = value != 0
    elif isinstance(value, str):
        valid = bool(_CHAT_USERNAME.fullmatch(value))
        if _CHAT_ID.fullmatch(value):
            valid = int(value) != 0
    else:
        valid = False
    if not valid:
        raise IndexDataError(f"Item {item_id} has an invalid Telegram chat ID.")


def validate_index(index):
    if not isinstance(index, dict):
        raise IndexDataError("Telegram index must be a JSON object.")
    if set(index) - {"version", "type", "aliases", "items"}:
        raise IndexDataError("Telegram index contains unsupported fields.")
    if index.get("version") != "2.0" or index.get("type") != "telegram_reference_index":
        raise IndexDataError("Telegram index must use schema version 2.0.")

    aliases = index.get("aliases")
    items = index.get("items")
    if not isinstance(aliases, dict) or not isinstance(items, list):
        raise IndexDataError("Telegram index must contain aliases and items.")

    seen_ids = set()
    for item in items:
        if not isinstance(item, dict):
            raise IndexDataError("Telegram index items must be JSON objects.")
        if set(item) - _ITEM_FIELDS:
            raise IndexDataError("Telegram index item contains unsupported fields.")
        item_id = item.get("item_id")
        if not isinstance(item_id, str) or not _ITEM_ID.fullmatch(item_id):
            raise IndexDataError("Every item must have a valid item_id.")
        if item_id in seen_ids:
            raise IndexDataError(f"Duplicate item_id: {item_id}")
        seen_ids.add(item_id)

        for field in ("title", "category", "file_type", "status"):
            if not isinstance(item.get(field), str) or not item[field].strip():
                raise IndexDataError(f"Item {item_id} must have a non-empty {field}.")
        for field in ("description", "file_name", "thumbnail"):
            if not isinstance(item.get(field), str):
                raise IndexDataError(f"Item {item_id} must have a string {field}.")
        if not isinstance(item.get("tags"), list) or any(
            not isinstance(tag, str) for tag in item["tags"]
        ):
            raise IndexDataError(f"Item {item_id} must have a string tags list.")
        if not isinstance(item.get("access_granted"), bool):
            raise IndexDataError(f"Item {item_id} must have a boolean access_granted.")
        if not isinstance(item.get("is_demo"), bool):
            raise IndexDataError(f"Item {item_id} must have a boolean is_demo.")
        created_at = item.get("created_at")
        if not isinstance(created_at, str):
            raise IndexDataError(f"Item {item_id} must have a valid created_at timestamp.")
        try:
            timestamp = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
            if timestamp.tzinfo is None:
                raise ValueError("Timezone is required.")
        except ValueError as exc:
            raise IndexDataError(f"Item {item_id} must have a valid created_at timestamp.") from exc

        chat_id = item.get("telegram_chat_id")
        message_id = item.get("telegram_message_id")
        _validate_chat_id(chat_id, item_id)
        if message_id is not None and (
            isinstance(message_id, bool) or not isinstance(message_id, int) or message_id <= 0
        ):
            raise IndexDataError(f"Item {item_id} has an invalid Telegram message ID.")
        if (chat_id is None) != (message_id is None):
            raise IndexDataError(f"Item {item_id} must set both Telegram IDs or neither.")

    for alias, item_id in aliases.items():
        if not isinstance(alias, str) or not alias.strip() or not isinstance(item_id, str) or item_id not in seen_ids:
            raise IndexDataError("Every alias must point to an existing item_id.")

    return index


def read_index(root):
    path = Path(root) / "data" / "index_data.json"
    try:
        index = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise IndexDataError(f"Could not read Telegram index: {exc}") from exc
    return validate_index(index)
