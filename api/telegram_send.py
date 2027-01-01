import hashlib
import hmac
import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from urllib.parse import parse_qsl


ROOT = Path(__file__).resolve().parent.parent
MAX_INIT_DATA_AGE = 86400


def delivery_enabled():
    return (
        os.getenv("TELEGRAM_DELIVERY_ENABLED", "").lower() == "true"
        and bool(os.getenv("TELEGRAM_BOT_TOKEN"))
    )


def validate_init_data(init_data, bot_token, now=None):
    if not isinstance(init_data, str) or not init_data or len(init_data) > 4096:
        raise ValueError("Open this page from the Telegram bot to verify your account.")

    pairs = parse_qsl(init_data, keep_blank_values=True, strict_parsing=True)
    if len({key for key, _ in pairs}) != len(pairs):
        raise ValueError("Telegram authorization data is invalid.")
    values = dict(pairs)
    received_hash = values.pop("hash", None)
    if not received_hash or not re.fullmatch(r"[a-fA-F0-9]{64}", received_hash):
        raise ValueError("Telegram authorization data is invalid.")

    check_string = "\n".join(f"{key}={value}" for key, value in sorted(values.items()))
    secret_key = hmac.new(b"WebAppData", bot_token.encode("utf-8"), hashlib.sha256).digest()
    expected_hash = hmac.new(secret_key, check_string.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected_hash, received_hash.lower()):
        raise ValueError("Telegram authorization could not be verified.")

    try:
        auth_date = int(values["auth_date"])
        user = json.loads(values["user"])
        user_id = int(user["id"])
        if user_id <= 0:
            raise ValueError("Telegram authorization data is incomplete.")
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise ValueError("Telegram authorization data is incomplete.") from exc

    current_time = int(time.time() if now is None else now)
    if auth_date > current_time or current_time - auth_date > MAX_INIT_DATA_AGE:
        raise ValueError("Telegram authorization has expired. Reopen this page from the bot.")
    return user_id


def _read_items():
    index = json.loads((ROOT / "data" / "index_data.json").read_text(encoding="utf-8"))
    if not isinstance(index, dict) or not isinstance(index.get("items"), list):
        raise ValueError("Telegram index has an invalid format.")
    if any(not isinstance(item, dict) for item in index["items"]):
        raise ValueError("Telegram index has an invalid item.")
    return index["items"]


def _copy_message(token, user_id, item_id, source_chat, message_id):
    api_url = f"https://api.telegram.org/bot{token}/copyMessage"
    body = json.dumps({
        "chat_id": user_id,
        "from_chat_id": source_chat,
        "message_id": message_id,
    }).encode("utf-8")
    request = Request(api_url, data=body, method="POST", headers={
        "Content-Type": "application/json",
    })
    try:
        with urlopen(request, timeout=8) as response:
            telegram_result = json.loads(response.read().decode("utf-8"))
        return item_id, bool(telegram_result.get("ok"))
    except (HTTPError, json.JSONDecodeError):
        return item_id, False
    except (URLError, TimeoutError):
        return item_id, False


class handler(BaseHTTPRequestHandler):
    def _json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.end_headers()

    def do_GET(self):
        enabled = delivery_enabled()
        self._json(200, {
            "enabled": enabled,
            "message": None if enabled else "Telegram delivery is temporarily disabled.",
        })

    def do_POST(self):
        token = os.getenv("TELEGRAM_BOT_TOKEN")
        if not delivery_enabled():
            self._json(503, {"error": "Telegram delivery is temporarily disabled."})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length > 16384:
                self._json(413, {"error": "Request is too large."})
                return
            try:
                payload = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError:
                self._json(400, {"error": "Invalid JSON."})
                return
            if not isinstance(payload, dict):
                self._json(400, {"error": "Invalid request."})
                return
            try:
                user_id = validate_init_data(payload.get("init_data"), token)
            except ValueError as exc:
                self._json(401, {"error": str(exc)})
                return
            requested_ids = payload.get("item_ids")
            if not isinstance(requested_ids, list) or not requested_ids:
                self._json(400, {"error": "Select at least one item."})
                return
            if len(requested_ids) > 10 or any(not isinstance(item_id, str) for item_id in requested_ids):
                self._json(400, {"error": "Select up to 10 valid items."})
                return

            items_by_id = {item.get("item_id"): item for item in _read_items()}
            results_by_id = {}
            sendable = []
            for item_id in dict.fromkeys(requested_ids):
                item = items_by_id.get(item_id)
                if not item:
                    results_by_id[item_id] = {"item_id": item_id, "sent": False, "error": "Item not found."}
                    continue
                source_chat = item.get("telegram_chat_id")
                message_id = item.get("telegram_message_id")
                if (not item.get("access_granted", False)
                        or str(item.get("status", "")).lower() != "active"
                        or not isinstance(source_chat, (str, int))
                        or not re.fullmatch(r"(?:-?\d+|@[A-Za-z0-9_]{5,32})", str(source_chat))
                        or not isinstance(message_id, int)
                        or message_id <= 0):
                    results_by_id[item_id] = {
                        "item_id": item_id,
                        "sent": False,
                        "error": "Telegram source message is not configured for this item.",
                    }
                    continue
                sendable.append((item_id, source_chat, message_id))

            if sendable:
                with ThreadPoolExecutor(max_workers=min(5, len(sendable))) as executor:
                    futures = [
                        executor.submit(_copy_message, token, user_id, item_id, source_chat, message_id)
                        for item_id, source_chat, message_id in sendable
                    ]
                    for future in as_completed(futures):
                        item_id, sent = future.result()
                        results_by_id[item_id] = {
                            "item_id": item_id,
                            "sent": sent,
                            **({} if sent else {"error": "Telegram could not copy this message."}),
                        }

            results = [results_by_id[item_id] for item_id in dict.fromkeys(requested_ids)]
            self._json(200, {
                "sent": sum(1 for result in results if result["sent"]),
                "failed": sum(1 for result in results if not result["sent"]),
                "results": results,
            })
        except (OSError, ValueError) as exc:
            self._json(500, {"error": str(exc)})
