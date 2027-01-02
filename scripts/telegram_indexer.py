#!/usr/bin/env python3
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from api.index_data import read_index, validate_index, write_index


CONFIG_PATH = ROOT / "config" / "telegram-indexer.json"
STATE_PATH = ROOT / "data" / "telegram_indexer_state.json"
INDEX_PATH = ROOT / "data" / "index_data.json"
STATE_FIELDS = {
    "version",
    "type",
    "offset",
    "last_update_id",
    "last_indexed_at",
}
MEDIA_FIELDS = (
    "document",
    "video",
    "photo",
    "animation",
    "audio",
    "voice",
    "video_note",
    "sticker",
)


def _read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not read {path.relative_to(ROOT)}: {exc}") from exc


def validate_config(config):
    if not isinstance(config, dict) or set(config) != {"version", "type", "sources"}:
        raise ValueError("Telegram indexer config has an invalid shape.")
    if config["version"] != "1.0" or config["type"] != "telegram_indexer_config":
        raise ValueError("Telegram indexer config must use version 1.0.")
    sources = config["sources"]
    if not isinstance(sources, list):
        raise ValueError("Telegram indexer sources must be a list.")

    by_chat_id = {}
    for source in sources:
        if not isinstance(source, dict) or set(source) != {
            "chat_id",
            "category",
            "tags",
            "enabled",
            "access_granted",
        }:
            raise ValueError("Each Telegram source has an invalid shape.")
        chat_id = source["chat_id"]
        if isinstance(chat_id, bool) or not isinstance(chat_id, (int, str)):
            raise ValueError("Telegram source chat IDs must be negative numeric IDs.")
        try:
            numeric_chat_id = int(chat_id)
        except ValueError as exc:
            raise ValueError("Telegram source chat IDs must be negative numeric IDs.") from exc
        if numeric_chat_id >= 0 or str(numeric_chat_id) != str(chat_id):
            raise ValueError("Telegram source chat IDs must be canonical negative numeric IDs.")
        if not isinstance(source["category"], str) or not source["category"].strip():
            raise ValueError("Every Telegram source needs a category.")
        if not isinstance(source["tags"], list) or any(
            not isinstance(tag, str) or not tag.strip() for tag in source["tags"]
        ):
            raise ValueError("Telegram source tags must be non-empty strings.")
        if not isinstance(source["enabled"], bool) or not isinstance(source["access_granted"], bool):
            raise ValueError("Telegram source enabled/access_granted fields must be booleans.")
        key = str(numeric_chat_id)
        if key in by_chat_id:
            raise ValueError(f"Duplicate Telegram source chat ID: {key}")
        by_chat_id[key] = source

    return by_chat_id


def validate_state(state):
    if not isinstance(state, dict) or set(state) != STATE_FIELDS:
        raise ValueError("Telegram indexer state has an invalid shape.")
    if state["version"] != "1.0" or state["type"] != "telegram_indexer_state":
        raise ValueError("Telegram indexer state must use version 1.0.")
    offset = state["offset"]
    last_update_id = state["last_update_id"]
    if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
        raise ValueError("Telegram indexer offset must be a non-negative integer.")
    if last_update_id is not None and (
        isinstance(last_update_id, bool)
        or not isinstance(last_update_id, int)
        or last_update_id < 0
    ):
        raise ValueError("Telegram last_update_id must be a non-negative integer or null.")
    last_indexed_at = state["last_indexed_at"]
    if last_indexed_at is not None:
        if not isinstance(last_indexed_at, str):
            raise ValueError("Telegram last_indexed_at must be a timestamp or null.")
        try:
            timestamp = datetime.fromisoformat(last_indexed_at.replace("Z", "+00:00"))
            if timestamp.tzinfo is None:
                raise ValueError("Timezone is required.")
        except ValueError as exc:
            raise ValueError("Telegram last_indexed_at must be a valid timestamp.") from exc
    return state


def _media_type(post):
    for field in MEDIA_FIELDS:
        if field in post:
            return field, post[field]
    return "text", {}


def _unique_tags(source_tags, text):
    values = []
    seen = set()
    candidates = list(source_tags) + re.findall(r"(?<!\w)#([\w-]{1,48})", text, re.UNICODE)
    for tag in candidates:
        clean = tag.strip().lstrip("#")
        key = clean.casefold()
        if clean and key not in seen:
            seen.add(key)
            values.append(clean)
        if len(values) >= 40:
            break
    return values


def _item_from_post(post, source):
    chat_id = post["chat"]["id"]
    message_id = post["message_id"]
    media_type, media = _media_type(post)
    if isinstance(media, list):
        media = media[-1] if media else {}
    if not isinstance(media, dict):
        media = {}

    text = str(post.get("text") or post.get("caption") or "").strip()
    compact_text = " ".join(text.split())
    file_name = str(media.get("file_name") or f"{media_type}_{message_id}")
    title = compact_text[:160] or file_name[:160]
    message_date = post.get("date")
    if isinstance(message_date, bool) or not isinstance(message_date, int) or message_date < 0:
        raise ValueError("Telegram channel post has an invalid date.")
    created_at = datetime.fromtimestamp(message_date, timezone.utc).isoformat().replace("+00:00", "Z")
    chat_part = str(chat_id).replace("-", "n")
    item_id = f"TG_{chat_part}_{message_id}"
    access_granted = source["access_granted"]

    return {
        "item_id": item_id,
        "title": title,
        "description": compact_text[:500],
        "category": source["category"].strip(),
        "file_name": file_name,
        "file_type": media_type,
        "telegram_chat_id": chat_id,
        "telegram_message_id": message_id,
        "thumbnail": "",
        "tags": _unique_tags(source["tags"], text),
        "access_granted": access_granted,
        "status": "active" if access_granted else "inactive",
        "is_demo": False,
        "created_at": created_at,
    }


def discover_chat_ids(updates):
    discoveries = {}
    for update in updates:
        if not isinstance(update, dict):
            continue
        post = update.get("channel_post") or update.get("edited_channel_post")
        if not isinstance(post, dict):
            continue
        chat = post.get("chat")
        if not isinstance(chat, dict) or chat.get("type") != "channel":
            continue
        chat_id = chat.get("id")
        if isinstance(chat_id, int) and not isinstance(chat_id, bool) and chat_id < 0:
            discoveries[str(chat_id)] = str(chat.get("title") or chat.get("username") or "Telegram channel")
    return discoveries


def apply_updates(index, config, state, updates, now=None):
    validate_index(index)
    sources = validate_config(config)
    state = validate_state(dict(state))
    if not isinstance(updates, list):
        raise ValueError("Telegram updates must be a list.")
    if not updates:
        return index, state, 0

    items = {item["item_id"]: item for item in index["items"]}
    update_ids = []
    indexed = 0
    for update in updates:
        if not isinstance(update, dict):
            raise ValueError("Telegram update must be a JSON object.")
        update_id = update.get("update_id")
        if isinstance(update_id, bool) or not isinstance(update_id, int) or update_id < 0:
            raise ValueError("Telegram update has an invalid update_id.")
        update_ids.append(update_id)

        post = update.get("channel_post") or update.get("edited_channel_post")
        if not isinstance(post, dict):
            continue
        chat = post.get("chat")
        if not isinstance(chat, dict) or chat.get("type") != "channel":
            continue
        chat_id = chat.get("id")
        if isinstance(chat_id, bool) or not isinstance(chat_id, int):
            continue
        source = sources.get(str(chat_id))
        if not source or not source["enabled"]:
            continue
        message_id = post.get("message_id")
        if isinstance(message_id, bool) or not isinstance(message_id, int) or message_id <= 0:
            raise ValueError("Telegram channel post has an invalid message_id.")

        item = _item_from_post(post, source)
        previous = items.get(item["item_id"])
        if previous is None or item != previous:
            items[item["item_id"]] = item
            indexed += 1
        for tag in item["tags"]:
            index["aliases"].setdefault(tag.casefold(), item["item_id"])

    if update_ids:
        latest_id = max(update_ids)
        state["last_update_id"] = max(
            latest_id,
            state["last_update_id"] if state["last_update_id"] is not None else latest_id,
        )
        state["offset"] = max(state["offset"], latest_id + 1)
    if indexed:
        current_time = now or datetime.now(timezone.utc)
        state["last_indexed_at"] = current_time.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")

    index["items"] = list(items.values())
    validate_index(index)
    validate_state(state)
    return index, state, indexed


def fetch_updates(token, offset):
    url = f"https://api.telegram.org/bot{token}/getUpdates"
    payload = json.dumps({
        "offset": offset,
        "timeout": 10,
        "limit": 100,
        "allowed_updates": ["channel_post", "edited_channel_post"],
    }).encode("utf-8")
    request = Request(url, data=payload, method="POST", headers={
        "Content-Type": "application/json",
    })
    try:
        with urlopen(request, timeout=25) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        if exc.code == 409:
            raise RuntimeError("Telegram polling failed; make sure the indexer bot has no webhook.") from None
        raise RuntimeError(f"Telegram polling returned HTTP {exc.code}.") from None
    except (URLError, TimeoutError):
        raise RuntimeError("Could not reach the Telegram Bot API.") from None
    except json.JSONDecodeError:
        raise RuntimeError("Telegram returned invalid JSON.") from None

    if not isinstance(result, dict) or not result.get("ok") or not isinstance(result.get("result"), list):
        error_code = result.get("error_code") if isinstance(result, dict) else None
        if error_code == 409:
            raise RuntimeError("Telegram polling failed; make sure the indexer bot has no webhook.")
        raise RuntimeError("Telegram rejected the polling request.")
    return result["result"]


def _write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=path.parent,
        prefix=path.name + ".",
        suffix=".tmp",
        delete=False,
    ) as temporary:
        temporary.write(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
        temporary_path = Path(temporary.name)
    os.replace(temporary_path, path)


def run(discover_only=False):
    config = validate_config(_read_json(CONFIG_PATH))
    state = validate_state(_read_json(STATE_PATH))
    token = os.getenv("TELEGRAM_INDEXER_BOT_TOKEN")
    if not token:
        print("Telegram indexer skipped: TELEGRAM_INDEXER_BOT_TOKEN is not configured.")
        return 0
    if not discover_only and not any(source["enabled"] for source in config.values()):
        print("Telegram indexer skipped: configure at least one source in config/telegram-indexer.json.")
        return 0

    updates = fetch_updates(token, state["offset"])
    if discover_only:
        candidates = discover_chat_ids(updates)
        if candidates:
            for chat_id, title in sorted(candidates.items()):
                print(f"Discovered channel: chat_id={chat_id}, title={title}")
        else:
            print("No channel-post updates found. Post a new message in a channel with the indexer bot as admin, then retry.")
        print("Discovery mode does not consume updates or change the index.")
        return 0

    if not updates:
        print("Telegram index is current; no new channel-post updates.")
        return 0

    index = read_index(ROOT)
    updated_index, updated_state, indexed_count = apply_updates(index, _read_json(CONFIG_PATH), state, updates)
    if indexed_count:
        write_index(ROOT, updated_index)
    _write_json(STATE_PATH, updated_state)
    print(
        f"Processed {len(updates)} Telegram update(s); "
        f"indexed or updated {indexed_count} item(s); offset is {updated_state['offset']}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(run(os.getenv("DISCOVER_ONLY", "").lower() == "true"))
