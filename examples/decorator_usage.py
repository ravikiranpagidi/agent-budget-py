from agent_budget import BudgetPolicy, budgeted


@budgeted(BudgetPolicy(max_total_tokens=2000, max_llm_calls=2), name="demo-agent")
def run_agent(question: str, budget):
    budget.record_llm_call("example-model", prompt_tokens=700, completion_tokens=80)
    return f"answered: {question}"


print(run_agent("where is my order?"))

