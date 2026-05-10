import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

from agent_budget.cli import main


class AgentBudgetCliTest(unittest.TestCase):
    def test_cli_passes_for_trace_within_limits(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trace.json"
            path.write_text(
                '{"llm_calls": [{"model": "example", "prompt_tokens": 10, "completion_tokens": 5}], '
                '"tool_calls": [{"name": "search"}]}',
                encoding="utf-8",
            )

            with redirect_stdout(StringIO()):
                exit_code = main(["check", str(path), "--max-total-tokens", "100", "--max-tool-calls", "2"])

        self.assertEqual(exit_code, 0)

    def test_cli_fails_for_trace_over_limits(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trace.json"
            path.write_text(
                '{"llm_calls": [{"model": "example", "prompt_tokens": 100, "completion_tokens": 50}]}',
                encoding="utf-8",
            )

            with redirect_stdout(StringIO()):
                exit_code = main(["check", str(path), "--max-total-tokens", "100"])

        self.assertEqual(exit_code, 1)


if __name__ == "__main__":
    unittest.main()

