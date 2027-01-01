import hashlib
import hmac
import json
import os
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlencode

from api.telegram_send import delivery_enabled, validate_init_data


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
        for item in index["items"]:
            self.assertIn("telegram_chat_id", item)
            self.assertIn("telegram_message_id", item)
            self.assertNotIn("file_reference", item)


if __name__ == "__main__":
    unittest.main()
