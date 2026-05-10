import unittest

from agent_budget import BudgetExceeded, BudgetPolicy, budgeted


class BudgetedDecoratorTest(unittest.TestCase):
    def test_budget_is_injected(self):
        @budgeted(BudgetPolicy(max_total_tokens=1000))
        def run_agent(question, budget):
            budget.record_llm_call("example", prompt_tokens=100, completion_tokens=50)
            return question.upper()

        self.assertEqual(run_agent("hello"), "HELLO")

    def test_budget_exceeded_bubbles_up(self):
        @budgeted(BudgetPolicy(max_total_tokens=10))
        def run_agent(budget):
            budget.record_llm_call("example", prompt_tokens=20)

        with self.assertRaises(BudgetExceeded):
            run_agent()


if __name__ == "__main__":
    unittest.main()

