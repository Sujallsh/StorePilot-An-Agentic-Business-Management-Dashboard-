import os
import unittest
from unittest.mock import MagicMock, patch

from app.services.agent import StorePilotAgent


class StorePilotAgentTests(unittest.TestCase):
    @patch.dict(os.environ, {"OPENROUTER_API_KEY": ""}, clear=False)
    def test_missing_openrouter_key_uses_labelled_fallback(self) -> None:
        agent = StorePilotAgent()
        agent.api_key = ""
        response = agent.answer("How is marketing performing?")
        self.assertEqual(response.mode, "deterministic")
        self.assertIn("OpenRouter is not configured", response.warning)
        self.assertIn("Marketing spent", response.answer)

    @patch("app.services.agent.httpx.Client")
    def test_openrouter_uses_free_fallback_and_reports_actual_model(self, client_class: MagicMock) -> None:
        fake_response = MagicMock()
        fake_response.raise_for_status.return_value = None
        fake_response.json.return_value = {
            "model": "nvidia/test-free-model:free",
            "choices": [{"message": {"content": "The store is profitable in this test response."}}],
        }
        client_class.return_value.__enter__.return_value.post.return_value = fake_response

        agent = StorePilotAgent()
        agent.api_key = "sk-or-v1-test-key"
        response = agent.answer("How is the store performing?")

        self.assertEqual(response.mode, "openrouter")
        self.assertEqual(response.model, "nvidia/test-free-model:free")
        request_payload = client_class.return_value.__enter__.return_value.post.call_args.kwargs["json"]
        self.assertEqual(
            request_payload["models"],
            ["google/gemma-4-26b-a4b-it:free", "openrouter/free"],
        )


if __name__ == "__main__":
    unittest.main()
