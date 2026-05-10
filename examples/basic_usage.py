from agent_budget import AgentBudget, BudgetPolicy


budget = AgentBudget(
    BudgetPolicy(max_total_tokens=5000, max_llm_calls=3, max_tool_calls=5),
    name="support-agent",
)

with budget:
    budget.record_iteration()
    budget.record_llm_call("example-model", prompt_tokens=800, completion_tokens=120)
    budget.record_tool_call("search_docs")

print(budget.snapshot().usage.to_dict())

