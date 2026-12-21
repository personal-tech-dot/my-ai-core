import unittest
from ai.engine import answer

class CoreTests(unittest.TestCase):
    def test_greeting(self):
        self.assertIn("Hello", answer("hello")["answer"])

    def test_calculator(self):
        self.assertEqual(answer("calculate 25*4")["answer"], "100")

    def test_tools(self):
        self.assertIn("calculator", answer("tools")["answer"])

    def test_text_stats(self):
        self.assertIn("Words: 2", answer("count words: Hello world")["answer"])

    def test_natural_language_calculation(self):
        self.assertEqual(answer("what is 25 times 4?")["answer"], "100")

    def test_natural_language_word_count(self):
        self.assertIn("Words: 2", answer("how many words are in: Hello world")["answer"])

    def test_empty_prompt(self):
        self.assertIn("Please enter", answer("")["answer"])

    def test_calculator_rejects_division_by_zero(self):
        self.assertIn("couldn't calculate", answer("calculate 1/0")["answer"].lower())

    def test_offline_language_capabilities_are_clear(self):
        result = answer("Can you send me a video?")

        self.assertIn("running offline", result["answer"])
        self.assertIn("offline-language", result["engine"])

    def test_offline_reasoning_limit_is_clear(self):
        result = answer("Why is the sky blue?")

        self.assertIn("not available", result["answer"])
        self.assertEqual(result["engine"], "offline-reasoning")

if __name__ == "__main__":
    unittest.main()
