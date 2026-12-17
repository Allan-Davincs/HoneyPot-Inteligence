import os
import unittest
from unittest.mock import patch

import gemini_client


class GeminiClientTests(unittest.TestCase):
    def test_uses_gemini_38_interactions_and_json_schema(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key", "GEMINI_MODEL": "gemini-3.8-flash"}):
            with patch("google.genai.Client") as make_client:
                interaction = make_client.return_value.interactions.create.return_value
                interaction.output_text = '{"status":"available"}'

                result = gemini_client.generate_json("Return a status object.")

        self.assertEqual(result, {"status": "available"})
        call = make_client.return_value.interactions.create.call_args.kwargs
        self.assertEqual(call["model"], "gemini-3.8-flash")
        self.assertFalse(call["store"])
        self.assertEqual(call["response_format"]["mime_type"], "application/json")
        self.assertIn("records", call["response_format"]["schema"]["properties"])

    def test_missing_key_uses_local_fallback(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            self.assertIsNone(gemini_client.generate_json("Return JSON."))

    def test_api_exception_uses_local_fallback(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}):
            with patch("google.genai.Client") as make_client:
                make_client.return_value.interactions.create.side_effect = TimeoutError()
                with self.assertLogs("gemini_client", level="WARNING") as captured:
                    self.assertIsNone(gemini_client.generate_json("Return JSON."))
        self.assertIn("TimeoutError", captured.output[0])
        self.assertNotIn("test-key", captured.output[0])


if __name__ == "__main__":
    unittest.main()
