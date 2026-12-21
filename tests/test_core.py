import unittest
from unittest.mock import patch
from ai.engine import answer
from ai.infrastructure.anthropic_client import generate_text

class CoreTests(unittest.TestCase):
    def test_greeting(self):
        self.assertIn("Hello", answer("hello")["answer"])

    def test_calculator(self):
        self.assertEqual(answer("calculate 25*4")["answer"], "100")

    def test_tools(self):
        self.assertIn("calculator", answer("tools")["answer"])

    def test_text_stats(self):
        self.assertIn("Words: 2", answer("count words: Hello world")["answer"])

    def test_empty_prompt(self):
        self.assertIn("Please enter", answer("")["answer"])

    def test_calculator_rejects_division_by_zero(self):
        self.assertIn("couldn't calculate", answer("calculate 1/0")["answer"].lower())

    @patch("ai.infrastructure.anthropic_client.urlopen")
    @patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}, clear=True)
    def test_language_engine_uses_anthropic(self, urlopen):
        response = unittest.mock.MagicMock()
        response.__enter__.return_value.read.return_value = (
            b'{"content":[{"type":"text","text":"I cannot send a video directly."}]}'
        )
        urlopen.return_value = response

        result = answer("Can you send me a video?")

        self.assertIn("cannot send a video", result["answer"])
        self.assertEqual(result["engine"], "anthropic-language")

    @patch("ai.infrastructure.anthropic_client.urlopen")
    @patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}, clear=True)
    def test_reasoning_intent_uses_reasoning_engine(self, urlopen):
        response = unittest.mock.MagicMock()
        response.__enter__.return_value.read.return_value = (
            b'{"content":[{"type":"text","text":"Because of light scattering."}]}'
        )
        urlopen.return_value = response

        result = answer("Why is the sky blue?")

        self.assertEqual(result["intent"], "reasoning")
        self.assertEqual(result["engine"], "anthropic-reasoning")

    @patch.dict("os.environ", {}, clear=True)
    def test_missing_anthropic_key_is_reported_as_error(self):
        result = answer("Can you send me a video?")

        self.assertFalse(result["success"])
        self.assertIn("ANTHROPIC_API_KEY", result["error"])

    @patch("ai.infrastructure.anthropic_client.urlopen")
    @patch.dict("os.environ", {"ANTHROPIC_API_KEY": "test-key"}, clear=True)
    def test_anthropic_client_sends_messages_request(self, urlopen):
        response = unittest.mock.MagicMock()
        response.__enter__.return_value.read.return_value = (
            b'{"content":[{"type":"text","text":"Hello"}]}'
        )
        urlopen.return_value = response

        self.assertEqual(generate_text("Hi", "Be helpful."), "Hello")
        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "https://api.anthropic.com/v1/messages")
        self.assertEqual(request.get_header("X-api-key"), "test-key")

if __name__ == "__main__":
    unittest.main()
