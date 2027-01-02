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
    root = Path(root)
    metadata_path = root / "index" / "metadata.json"
    index_path = root / "index" / "index.json"
    files_path = root / "index" / "files.json"
    documents_path = root / "index" / "documents.json"
    tags_path = root / "tags" / "tags.json"
    categories_path = root / "tags" / "categories.json"
    keywords_path = root / "tags" / "keywords.json"
    aliases_path = root / "tags" / "aliases.json"

    if metadata_path.exists() and index_path.exists() and files_path.exists():
        try:
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            index_doc = json.loads(index_path.read_text(encoding="utf-8"))
            files_doc = json.loads(files_path.read_text(encoding="utf-8"))
            tags_doc = json.loads(tags_path.read_text(encoding="utf-8")) if tags_path.exists() else {"tags": {}}
            categories_doc = json.loads(categories_path.read_text(encoding="utf-8")) if categories_path.exists() else {"categories": {}}
            aliases_doc = json.loads(aliases_path.read_text(encoding="utf-8")) if aliases_path.exists() else {"aliases": {}}
            if documents_path.exists():
                json.loads(documents_path.read_text(encoding="utf-8"))
            if keywords_path.exists():
                json.loads(keywords_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise IndexDataError(f"Could not read split Telegram index: {exc}") from exc

        if not isinstance(metadata, dict) or not isinstance(index_doc, dict):
            raise IndexDataError("Split Telegram index metadata or index has an invalid shape.")
        if not isinstance(index_doc.get("items"), list) or not isinstance(files_doc.get("files"), list):
            raise IndexDataError("Split Telegram index has an invalid items or files shape.")

        files_by_id = {}
        for file_entry in files_doc["files"]:
            if not isinstance(file_entry, dict) or not isinstance(file_entry.get("item_id"), str):
                raise IndexDataError("Split Telegram index has an invalid file entry.")
            files_by_id[file_entry["item_id"]] = file_entry

        tags_by_id = tags_doc.get("tags", {}) if isinstance(tags_doc, dict) else {}
        categories_by_id = categories_doc.get("categories", {}) if isinstance(categories_doc, dict) else {}
        aliases = aliases_doc.get("aliases", {}) if isinstance(aliases_doc, dict) else {}
        if not isinstance(tags_by_id, dict) or not isinstance(categories_by_id, dict) or not isinstance(aliases, dict):
            raise IndexDataError("Split Telegram index tags, categories, or aliases have an invalid shape.")

        items = []
        for base in index_doc["items"]:
            if not isinstance(base, dict) or not isinstance(base.get("item_id"), str):
                raise IndexDataError("Split Telegram index has an invalid item entry.")
            item_id = base["item_id"]
            file_entry = files_by_id.get(item_id)
            if file_entry is None:
                raise IndexDataError(f"Split Telegram index item {item_id} has no file metadata.")
            item = dict(base)
            item["category"] = categories_by_id.get(item_id, base.get("category", ""))
            item["file_name"] = file_entry.get("file_name", "")
            item["file_type"] = file_entry.get("file_type", "")
            item["thumbnail"] = file_entry.get("thumbnail", "")
            item["tags"] = tags_by_id.get(item_id, [])
            items.append(item)

        index = {
            "version": metadata.get("version"),
            "type": metadata.get("type"),
            "aliases": aliases,
            "items": items,
        }
        return validate_index(index)

    path = root / "data" / "index_data.json"
    try:
        index = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise IndexDataError(f"Could not read Telegram index: {exc}") from exc
    return validate_index(index)


def write_index(root, index):
    """Write the split JSON layout and keep data/index_data.json as a compatibility mirror."""
    root = Path(root)
    validate_index(index)

    index_dir = root / "index"
    tags_dir = root / "tags"
    index_dir.mkdir(parents=True, exist_ok=True)
    tags_dir.mkdir(parents=True, exist_ok=True)
    (root / "data").mkdir(parents=True, exist_ok=True)

    def atomic_write(path, value):
        temporary = path.with_name(path.name + ".tmp")
        temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temporary.replace(path)

    items = index["items"]
    item_ids = [item["item_id"] for item in items]
    atomic_write(index_dir / "metadata.json", {
        "version": "2.0",
        "type": "telegram_reference_index",
        "item_count": len(items),
    })
    atomic_write(index_dir / "index.json", {
        "items": [
            {
                "item_id": item["item_id"],
                "title": item["title"],
                "description": item["description"],
                "telegram_chat_id": item["telegram_chat_id"],
                "telegram_message_id": item["telegram_message_id"],
                "access_granted": item["access_granted"],
                "status": item["status"],
                "is_demo": item["is_demo"],
                "created_at": item["created_at"],
            }
            for item in items
        ]
    })
    atomic_write(index_dir / "files.json", {
        "files": [
            {
                "item_id": item["item_id"],
                "file_name": item["file_name"],
                "file_type": item["file_type"],
                "thumbnail": item["thumbnail"],
            }
            for item in items
        ]
    })
    atomic_write(index_dir / "documents.json", {
        "documents": [
            item["item_id"]
            for item in items
            if item["file_type"] == "document"
        ]
    })
    atomic_write(tags_dir / "tags.json", {
        "tags": {item["item_id"]: item["tags"] for item in items}
    })
    atomic_write(tags_dir / "categories.json", {
        "categories": {item["item_id"]: item["category"] for item in items}
    })
    atomic_write(tags_dir / "keywords.json", {
        "keywords": {
            item["item_id"]: sorted(set(
                str(item.get(field, "")).strip().lower()
                for field in ("title", "description", "category")
                if str(item.get(field, "")).strip()
            ))
            for item in items
        }
    })
    atomic_write(tags_dir / "aliases.json", {"aliases": index["aliases"]})
    atomic_write(root / "data" / "index_data.json", index)
