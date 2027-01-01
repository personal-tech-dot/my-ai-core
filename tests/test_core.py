import unittest
from unittest.mock import patch
from ai.engine import answer
from ai.worker import build_output, validate_job_id

class CoreTests(unittest.TestCase):
    def test_greeting(self):
        self.assertIn("Hello", answer("hello")["answer"])

    def test_calculator(self):
        self.assertEqual(answer("calculate 25*4")["answer"], "100")

    def test_tools(self):
        available = answer("tools")["answer"]
        self.assertIn("calculator", available)
        self.assertIn("unit_convert", available)
        self.assertIn("percentage", available)

    def test_text_stats(self):
        self.assertIn("Words: 2", answer("count words: Hello world")["answer"])

    def test_natural_language_calculation(self):
        self.assertEqual(answer("what is 25 times 4?")["answer"], "100")

    def test_natural_language_word_count(self):
        self.assertIn("Words: 2", answer("how many words are in: Hello world")["answer"])

    def test_burmese_arithmetic_and_word_count(self):
        self.assertEqual(answer("တွက် ၂၅ မြှောက် ၄")["answer"], "100")
        self.assertIn("Words: 2", answer("စကားလုံးရေတွက်: မင်္ဂလာပါ မိတ်ဆွေ")["answer"])

    @patch.dict("os.environ", {}, clear=True)
    def test_local_tools_do_not_require_api_key(self):
        self.assertEqual(answer("calculate 2 + 2")["answer"], "4")

    def test_percentage_calculation(self):
        result = answer("what is 15% of 200")

        self.assertEqual(result["answer"], "30")
        self.assertEqual(result["tool_used"], "percentage")
        self.assertEqual(answer("what is 15 percent of 200")["answer"], "30")
        self.assertEqual(answer("၂၀၀ ရဲ့ ၁၅ ရာခိုင်နှုန်း")["answer"], "30")

    def test_unit_conversion(self):
        self.assertEqual(answer("convert 5 km to m")["answer"], "5000 m")
        self.assertEqual(answer("convert 32 fahrenheit to celsius")["answer"], "0 °C")
        self.assertEqual(answer("convert 1 kg to lb")["answer"], "2.204623 lb")
        self.assertIn("not supported", answer("convert 5 km to kg")["answer"])
        self.assertIn("absolute zero", answer("convert -300 celsius to fahrenheit")["answer"])

    def test_date_calculations(self):
        self.assertEqual(answer("5 days after 2026-01-01")["answer"], "2026-01-06")
        self.assertEqual(answer("5 days after 2026-01-01")["intent"], "date")
        self.assertEqual(answer("days between 2026-01-01 and 2026-01-04")["answer"], "3 days")
        self.assertIn("Current UTC time is ", answer("what time is it")["answer"])

    def test_text_find_and_transform(self):
        self.assertEqual(answer('find "cat" in "Catapult cat"')["answer"], "Found 2 match(es).")
        self.assertEqual(answer("uppercase: hello world")["answer"], "HELLO WORLD")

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

    def test_searches_local_knowledge(self):
        result = answer("What is a language model?")

        self.assertIn("learned parameters", result["answer"])
        self.assertEqual(result["engine"], "offline-knowledge")
        self.assertEqual(result["knowledge_source"], "technology.json")

    def test_burmese_identity_uses_local_knowledge(self):
        result = answer("မင်းဘယ်သူလဲ")

        self.assertIn("my-ai-core", result["answer"])
        self.assertEqual(result["engine"], "offline-knowledge")
        self.assertIn("my-ai-core", answer("Who are you?")["answer"])

    def test_reasoning_prompt_can_use_local_knowledge(self):
        result = answer("How to test a hypothesis?")

        self.assertIn("testable predictions", result["answer"])
        self.assertEqual(result["engine"], "offline-knowledge")

    def test_worker_result_matches_polling_contract(self):
        output = build_output("job_example123", {"answer": "50", "engine": "offline"})

        self.assertEqual(output["status"], "COMPLETED")
        self.assertEqual(output["answer"], "50")
        self.assertEqual(output["result"], "50")

    def test_worker_preserves_failed_status(self):
        output = build_output("job_example123", {"success": False, "error": "failed"})

        self.assertEqual(output["status"], "FAILED")

    def test_worker_rejects_unsafe_job_ids(self):
        for job_id in ("../escape", "short", "bad/id", None):
            with self.subTest(job_id=job_id), self.assertRaises(ValueError):
                validate_job_id(job_id)

if __name__ == "__main__":
    unittest.main()
