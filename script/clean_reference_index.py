import argparse
import json
import re
from pathlib import Path

NOISE_EXACT = {"/", "/ai", "/start", "/help"}
HELP_PREFIXES = ("အသုံးပြုပုံ:",)


def normalize_text(value: str | None) -> str:
    if not value:
        return ""
    return re.sub(r"\s+", " ", value.strip().lower())


def is_noise_item(item: dict) -> tuple[bool, str]:
    file_type = (item.get("file_type") or "").strip().lower()
    title = normalize_text(item.get("title"))
    desc = normalize_text(item.get("description"))

    if file_type == "text":
        if title in NOISE_EXACT or desc in NOISE_EXACT:
            return True, "command_noise"
        if any(title.startswith(p) or desc.startswith(p) for p in HELP_PREFIXES):
            return True, "help_text"
    return False, ""


def clean_index(data: dict, drop_demo: bool = False) -> tuple[dict, list[dict]]:
    items = data.get("items")
    if not isinstance(items, list):
        raise ValueError("Expected 'items' list in telegram_reference_index.")

    seen_ids: set[str] = set()
    seen_tg_msgs: set[tuple[object, object]] = set()
    seen_text_keys: set[tuple[str, str]] = set()

    kept: list[dict] = []
    removed: list[dict] = []

    for item in items:
        item_id = str(item.get("item_id") or "")
        chat_id = item.get("telegram_chat_id")
        msg_id = item.get("telegram_message_id")
        tg_key = (chat_id, msg_id) if chat_id is not None and msg_id is not None else None

        if drop_demo and item.get("is_demo") is True:
            removed.append({"reason": "demo_item", "item": item})
            continue

        is_noise, noise_reason = is_noise_item(item)
        if is_noise:
            removed.append({"reason": noise_reason, "item": item})
            continue

        if item_id and item_id in seen_ids:
            removed.append({"reason": "duplicate_item_id", "item": item})
            continue

        if tg_key and tg_key in seen_tg_msgs:
            removed.append({"reason": "duplicate_telegram_msg", "item": item})
            continue

        if (item.get("file_type") or "").strip().lower() == "text":
            text_key = (normalize_text(item.get("title")), normalize_text(item.get("description")))
            if text_key in seen_text_keys:
                removed.append({"reason": "duplicate_text_content", "item": item})
                continue
            seen_text_keys.add(text_key)

        if item_id:
            seen_ids.add(item_id)
        if tg_key:
            seen_tg_msgs.add(tg_key)

        # Normalize tags lightly without dropping existing data
        tags = item.get("tags")
        if isinstance(tags, list):
            item = {**item, "tags": [t.strip() if isinstance(t, str) else t for t in tags]}

        kept.append(item)

    kept_ids = {str(it.get("item_id")) for it in kept if it.get("item_id")}
    aliases = data.get("aliases")
    cleaned_aliases = (
        {k: v for k, v in aliases.items() if str(v) in kept_ids}
        if isinstance(aliases, dict)
        else {}
    )

    cleaned = {**data, "items": kept, "aliases": cleaned_aliases}
    return cleaned, removed


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/index_data.json")
    parser.add_argument("--removed-out", default="/tmp/index_removed.json")
    parser.add_argument("--drop-demo", action="store_true")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    path = Path(args.input)
    data = json.loads(path.read_text(encoding="utf-8"))
    cleaned, removed = clean_index(data, drop_demo=args.drop_demo)

    Path(args.removed_out).write_text(
        json.dumps(removed, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Kept: {len(cleaned['items'])} | Removed: {len(removed)} | Aliases: {len(cleaned['aliases'])}")

    if args.apply:
        path.write_text(json.dumps(cleaned, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Updated {path}")


if __name__ == "__main__":
    main()
