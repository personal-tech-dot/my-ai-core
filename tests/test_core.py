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

    def test_empty_prompt(self):
        self.assertIn("Please enter", answer("")["answer"])

    def test_calculator_rejects_division_by_zero(self):
        self.assertIn("couldn't calculate", answer("calculate 1/0")["answer"].lower())

if __name__ == "__main__":
    unittest.main()
