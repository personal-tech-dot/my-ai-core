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

if __name__ == "__main__":
    unittest.main()
