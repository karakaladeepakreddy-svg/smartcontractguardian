"""The analyzer must keep its built-in findings when Ollama is not running."""

import os
import unittest
from pathlib import Path
from unittest.mock import patch

from llm_agents.agents.analyzer import AnalyzerAgent
from llm_agents.config import ModelConfig


class OfflineRetriever:
    def invoke(self, query):
        raise ConnectionError("Failed to connect to Ollama")


class AnalyzerWithoutOllamaTests(unittest.TestCase):
    def test_findings_survive_when_ollama_is_closed(self):
        path = Path(__file__).resolve().parent.parent / "Testing Sol contracts" / "OwnershipBug.sol"
        analyzer = AnalyzerAgent(OfflineRetriever(), model_config=ModelConfig())
        with patch.object(analyzer, "_call_llm", side_effect=ConnectionError("offline")):
            result = analyzer.analyze({"source_code": path.read_text(encoding="utf-8"), "function_details": []})

        self.assertNotIn("error", result)
        self.assertIn("access_control", {item["vulnerability_type"] for item in result["vulnerabilities"]})

    def test_request_timeout_can_be_set_in_the_environment(self):
        with patch.dict(os.environ, {"OLLAMA_REQUEST_TIMEOUT": "900"}):
            self.assertEqual(ModelConfig().ollama_request_timeout, 900)
        with patch.dict(os.environ, {"OLLAMA_REQUEST_TIMEOUT": ""}):
            self.assertEqual(ModelConfig().ollama_request_timeout, 180)


if __name__ == "__main__":
    unittest.main()
