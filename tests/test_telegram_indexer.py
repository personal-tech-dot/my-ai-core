import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import telegram_indexer


SAMPLE_INDEX = Path(__file__).parent / "fixtures" / "telegram_index.sample.json"


def source_config(chat_id=-1001234567890):
    return {
        "version": "1.0",
        "type": "telegram_indexer_config",
        "sources": [{
            "chat_id": chat_id,
            "category": "Reference",
            "tags": ["knowledge"],
            "enabled": True,
            "access_granted": True,
        }],
    }


def channel_update(update_id=10, message_id=42, text="New #topic", chat_id=-1001234567890):
    return {
        "update_id": update_id,
        "channel_post": {
            "message_id": message_id,
            "date": 1700000000,
            "chat": {"id": chat_id, "type": "channel", "title": "Sample Channel"},
            "text": text,
            "document": {"file_name": "reference.pdf"},
        },
    }


class TelegramIndexerTests(unittest.TestCase):
    def setUp(self):
        self.index = json.loads(SAMPLE_INDEX.read_text(encoding="utf-8"))
        self.state = {
            "version": "1.0",
            "type": "telegram_indexer_state",
            "offset": 0,
            "last_update_id": None,
            "last_indexed_at": None,
        }

    def test_validates_source_config_and_polling_state(self):
        self.assertIn("-1001234567890", telegram_indexer.validate_config(source_config()))
        telegram_indexer.validate_state(self.state)

        invalid_config = source_config(chat_id="-0100")
        with self.assertRaisesRegex(ValueError, "canonical"):
            telegram_indexer.validate_config(invalid_config)

        invalid_state = dict(self.state, offset=-1)
        with self.assertRaisesRegex(ValueError, "non-negative"):
            telegram_indexer.validate_state(invalid_state)

    def test_indexes_channel_post_and_advances_offset_once(self):
        updated, state, count = telegram_indexer.apply_updates(
            self.index, source_config(), self.state, [channel_update()]
        )

        self.assertEqual(count, 1)
        self.assertEqual(state["offset"], 11)
        self.assertEqual(state["last_update_id"], 10)
        self.assertEqual(len(updated["items"]), 2)
        item = updated["items"][-1]
        self.assertEqual(item["item_id"], "TG_n1001234567890_42")
        self.assertEqual(item["telegram_chat_id"], -1001234567890)
        self.assertEqual(item["file_name"], "reference.pdf")
        self.assertEqual(item["tags"], ["knowledge", "topic"])
        self.assertEqual(updated["aliases"]["topic"], item["item_id"])

    def test_edited_post_upserts_existing_item(self):
        edited = channel_update(text="Original title", update_id=11)
        index, state, count = telegram_indexer.apply_updates(
            self.index, source_config(), self.state, [edited]
        )
        edited["update_id"] = 12
        edited["edited_channel_post"] = edited.pop("channel_post")
        edited["edited_channel_post"]["text"] = "Updated title"
        index, state, count = telegram_indexer.apply_updates(
            index, source_config(), state, [edited]
        )

        self.assertEqual(count, 1)
        self.assertEqual(len(index["items"]), 2)
        self.assertEqual(index["items"][-1]["title"], "Updated title")
        self.assertEqual(state["offset"], 13)

    def test_ignores_unallowed_channel_but_advances_update_offset(self):
        index, state, count = telegram_indexer.apply_updates(
            self.index, source_config(chat_id=-100999), self.state, [channel_update()]
        )

        self.assertEqual(count, 0)
        self.assertEqual(len(index["items"]), 1)
        self.assertEqual(state["offset"], 11)

    def test_discovery_only_reports_pending_channel_without_consuming_updates(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config_path = root / "config.json"
            state_path = root / "state.json"
            config_path.write_text(json.dumps(source_config()), encoding="utf-8")
            state_path.write_text(json.dumps(self.state), encoding="utf-8")
            with (
                patch.object(telegram_indexer, "CONFIG_PATH", config_path),
                patch.object(telegram_indexer, "STATE_PATH", state_path),
                patch.object(telegram_indexer, "fetch_updates", return_value=[channel_update()]),
                patch.dict("os.environ", {"TELEGRAM_INDEXER_BOT_TOKEN": "test-token"}),
                patch("builtins.print") as print_output,
            ):
                self.assertEqual(telegram_indexer.run(discover_only=True), 0)

            print_output.assert_any_call(
                "Discovered channel: chat_id=-1001234567890, title=Sample Channel"
            )
            self.assertEqual(json.loads(state_path.read_text(encoding="utf-8"))["offset"], 0)


if __name__ == "__main__":
    unittest.main()
