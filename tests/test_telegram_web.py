import hashlib
import hmac
import io
import json
import os
import shutil
import tempfile
import time
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from unittest.mock import patch
from urllib.parse import urlencode
from urllib.request import Request, urlopen as http_urlopen

from ai.engines.tools.engine import TOOL_REGISTRY
from api.engines import ENGINES
from api.index_data import IndexDataError, read_index, validate_index, write_index
from api.search import handler as SearchHandler
from api.telegram_send import delivery_enabled, handler as TelegramSendHandler, validate_init_data


FIXTURE_INDEX = Path(__file__).parent / "fixtures" / "telegram_index.sample.json"


class QuietSearchHandler(SearchHandler):
    def log_message(self, format, *args):
        pass


class QuietTelegramSendHandler(TelegramSendHandler):
    def log_message(self, format, *args):
        pass


def start_server(handler_class):
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_class)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


class TelegramWebTests(unittest.TestCase):
    def build_init_data(self, token, user_id=12345, auth_date=None):
        values = {
            "auth_date": str(auth_date if auth_date is not None else int(time.time())),
            "user": json.dumps({"id": user_id, "first_name": "Test"}, separators=(",", ":")),
        }
        check_string = "\n".join(f"{key}={value}" for key, value in sorted(values.items()))
        secret_key = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
        values["hash"] = hmac.new(secret_key, check_string.encode(), hashlib.sha256).hexdigest()
        return urlencode(values)

    def test_valid_signed_telegram_session(self):
        token = "test-token"
        init_data = self.build_init_data(token, user_id=456)

        self.assertEqual(validate_init_data(init_data, token), 456)

    def test_delivery_is_disabled_unless_explicitly_enabled(self):
        with patch.dict(os.environ, {"TELEGRAM_BOT_TOKEN": "test-token"}, clear=True):
            self.assertFalse(delivery_enabled())

        with patch.dict(os.environ, {"TELEGRAM_DELIVERY_ENABLED": "true"}, clear=True):
            self.assertFalse(delivery_enabled())

        with patch.dict(os.environ, {
            "TELEGRAM_BOT_TOKEN": "test-token",
            "TELEGRAM_DELIVERY_ENABLED": "true",
        }, clear=True):
            self.assertTrue(delivery_enabled())

    def test_rejects_modified_and_expired_sessions(self):
        token = "test-token"
        now = int(time.time())
        valid = self.build_init_data(token, auth_date=now - 86401)
        modified = self.build_init_data(token).replace("first_name%22%3A%22Test", "first_name%22%3A%22Evil")

        with self.assertRaisesRegex(ValueError, "expired"):
            validate_init_data(valid, token, now=now)
        with self.assertRaisesRegex(ValueError, "verified"):
            validate_init_data(modified, token, now=now)

    def test_index_uses_telegram_reference_schema_without_original_content(self):
        index_path = Path(__file__).resolve().parents[1] / "data" / "index_data.json"
        index = json.loads(index_path.read_text(encoding="utf-8"))

        self.assertEqual(index["type"], "telegram_reference_index")
        self.assertEqual(read_index(index_path.parents[1])["items"], index["items"])
        for item in index["items"]:
            self.assertIn("telegram_chat_id", item)
            self.assertIn("telegram_message_id", item)
            self.assertNotIn("file_reference", item)

    def test_split_index_layout_round_trips_without_changing_legacy_index(self):
        repository_root = Path(__file__).resolve().parents[1]
        legacy = read_index(repository_root)
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / "data").mkdir()
            write_index(root, legacy)
            split = read_index(root)

            self.assertEqual(split, legacy)
            self.assertTrue((root / "index" / "index.json").exists())
            self.assertTrue((root / "index" / "files.json").exists())
            self.assertTrue((root / "index" / "documents.json").exists())
            self.assertTrue((root / "index" / "metadata.json").exists())
            self.assertTrue((root / "tags" / "aliases.json").exists())

    def test_index_rejects_partial_or_dangling_telegram_references(self):
        index = json.loads(FIXTURE_INDEX.read_text(encoding="utf-8"))
        index["items"][0]["telegram_message_id"] = None

        with self.assertRaisesRegex(IndexDataError, "both Telegram IDs"):
            validate_index(index)

        index = json.loads(FIXTURE_INDEX.read_text(encoding="utf-8"))
        index["aliases"]["unknown"] = "MISSING001"
        with self.assertRaisesRegex(IndexDataError, "existing item_id"):
            validate_index(index)

    def test_engine_and_tool_json_registries_match_runtime(self):
        repository_root = Path(__file__).resolve().parents[1]
        engine_config = json.loads(
            (repository_root / "config" / "engines.json").read_text(encoding="utf-8")
        )
        tool_registry = json.loads(
            (repository_root / "tools" / "registry.json").read_text(encoding="utf-8")
        )
        enabled_engines = {
            name for name, config in engine_config.items() if config.get("enabled")
        }
        configured_tools = {tool["name"] for tool in tool_registry["tools"] if tool["enabled"]}

        self.assertTrue(enabled_engines <= ENGINES.keys())
        self.assertEqual(configured_tools, set(TOOL_REGISTRY))

    def test_sample_file_search_and_mocked_telegram_delivery(self):
        token = "sample-test-token"
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            data_dir = root / "data"
            data_dir.mkdir()
            shutil.copyfile(FIXTURE_INDEX, data_dir / "index_data.json")
            with patch("api.search.ROOT", root):
                server, thread = start_server(QuietSearchHandler)
                try:
                    result = json.load(http_urlopen(
                        f"http://127.0.0.1:{server.server_port}/?q=sample"
                    ))
                finally:
                    server.shutdown()
                    server.server_close()
                    thread.join(timeout=2)

            self.assertEqual(result["count"], 1)
            self.assertEqual(result["items"][0]["item_id"], "SAMPLE001")
            self.assertTrue(result["items"][0]["has_telegram_source"])
            self.assertNotIn("telegram_chat_id", result["items"][0])

            init_data = self.build_init_data(token, user_id=456)
            fake_telegram_response = io.BytesIO(
                b'{"ok":true,"result":{"message_id":91}}'
            )
            with (
                patch("api.telegram_send.ROOT", root),
                patch.dict(os.environ, {
                    "TELEGRAM_BOT_TOKEN": token,
                    "TELEGRAM_DELIVERY_ENABLED": "true",
                }, clear=True),
                patch("api.telegram_send.urlopen", return_value=fake_telegram_response) as send,
            ):
                server, thread = start_server(QuietTelegramSendHandler)
                try:
                    request = Request(
                        f"http://127.0.0.1:{server.server_port}/",
                        data=json.dumps({
                            "init_data": init_data,
                            "item_ids": ["SAMPLE001"],
                        }).encode(),
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    delivery = json.load(http_urlopen(request))
                finally:
                    server.shutdown()
                    server.server_close()
                    thread.join(timeout=2)

            self.assertEqual(delivery["sent"], 1)
            self.assertEqual(delivery["failed"], 0)
            telegram_request = send.call_args.args[0]
            self.assertIn("/copyMessage", telegram_request.full_url)
            copied = json.loads(telegram_request.data)
            self.assertEqual(copied, {
                "chat_id": 456,
                "from_chat_id": "@sample_source",
                "message_id": 73,
            })


if __name__ == "__main__":
    unittest.main()
