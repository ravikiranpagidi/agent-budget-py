import unittest

from agent_budget import AgentBudget, BudgetExceeded, BudgetPolicy, PricingCatalog


class AgentBudgetTest(unittest.TestCase):
    def test_records_llm_usage(self):
        budget = AgentBudget(BudgetPolicy(max_total_tokens=2000))

        budget.record_llm_call("example", prompt_tokens=1000, completion_tokens=200)

        self.assertEqual(budget.usage.total_tokens, 1200)
        self.assertEqual(budget.usage.llm_calls, 1)

    def test_raises_when_token_limit_is_exceeded(self):
        budget = AgentBudget(BudgetPolicy(max_total_tokens=100))

        with self.assertRaises(BudgetExceeded) as caught:
            budget.record_llm_call("example", prompt_tokens=80, completion_tokens=30)

        self.assertEqual(caught.exception.snapshot.violations[0].code, "total_tokens_exceeded")

    def test_tool_call_limit_is_enforced(self):
        budget = AgentBudget(BudgetPolicy(max_tool_calls=1))
        budget.record_tool_call("search")

        with self.assertRaises(BudgetExceeded):
            budget.record_tool_call("search")

    def test_pricing_catalog_estimates_cost(self):
        pricing = PricingCatalog.from_dict({
            "example": {
                "prompt_usd_per_1m": 1.0,
                "completion_usd_per_1m": 2.0,
            }
        })
        budget = AgentBudget(BudgetPolicy(max_cost_usd=1.0), pricing=pricing)

        budget.record_llm_call("example", prompt_tokens=1000, completion_tokens=1000)

        self.assertAlmostEqual(budget.usage.cost_usd, 0.003)

    def test_remaining_returns_none_for_unset_limits(self):
        budget = AgentBudget(BudgetPolicy(max_llm_calls=3))
        budget.record_llm_call("example")

        remaining = budget.remaining()

        self.assertEqual(remaining["llm_calls"], 2)
        self.assertIsNone(remaining["total_tokens"])

    def test_call_tool_records_before_calling_function(self):
        budget = AgentBudget(BudgetPolicy(max_tool_calls=2))

        result = budget.call_tool("upper", lambda value: value.upper(), "hi")

        self.assertEqual(result, "HI")
        self.assertEqual(budget.usage.tool_calls, 1)

    def test_iteration_limit_is_enforced(self):
        budget = AgentBudget(BudgetPolicy(max_iterations=2))
        budget.record_iteration()
        budget.record_iteration()

        with self.assertRaises(BudgetExceeded):
            budget.record_iteration()

    def test_soft_mode_collects_violations_without_raising(self):
        budget = AgentBudget(BudgetPolicy(max_total_tokens=10, max_llm_calls=1), raise_on_exceeded=False)

        budget.record_llm_call("example", prompt_tokens=20)
        budget.record_llm_call("example", prompt_tokens=20)
        snapshot = budget.snapshot()

        self.assertEqual([item.code for item in snapshot.violations], [
            "total_tokens_exceeded",
            "llm_calls_exceeded",
        ])


if __name__ == "__main__":
    unittest.main()
