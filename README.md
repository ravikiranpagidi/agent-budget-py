# Agent Budget

Agent Budget is a small Python library for stopping agent runs before they spend too many tokens, call too many tools, retry forever, or run longer than expected.

It does not wrap a specific SDK. You keep your agent code. You record usage where it happens.

```python
from agent_budget import AgentBudget, BudgetPolicy


policy = BudgetPolicy(
    max_cost_usd=0.50,
    max_total_tokens=50_000,
    max_llm_calls=12,
    max_tool_calls=25,
    max_iterations=8,
)

budget = AgentBudget(policy, name="refund-agent")

with budget:
    budget.record_iteration()
    budget.record_llm_call(
        model="example-model",
        prompt_tokens=1200,
        completion_tokens=240,
        cost_usd=0.0031,
    )
    budget.record_tool_call("search_orders")

budget.check()
```

If the run crosses a limit, `BudgetExceeded` is raised with a readable snapshot.

For offline trace reports, you can collect all violations without raising on the first one:

```python
budget = AgentBudget(policy, raise_on_exceeded=False)
```

## What It Guards

- total tokens
- prompt tokens
- completion tokens
- estimated or supplied cost
- LLM call count
- tool call count
- loop iterations
- retries
- elapsed runtime

Use it as a circuit breaker around agent loops, CI fixtures, demos, and batch jobs.

## Pricing

Model prices change, so Agent Budget does not pretend a built-in catalog will stay correct. You can pass your own pricing table:

```python
from agent_budget import AgentBudget, BudgetPolicy, PricingCatalog


pricing = PricingCatalog.from_dict({
    "example-model": {
        "prompt_usd_per_1m": 0.25,
        "completion_usd_per_1m": 1.25
    }
})

budget = AgentBudget(BudgetPolicy(max_cost_usd=1.00), pricing=pricing)
budget.record_llm_call("example-model", prompt_tokens=10_000, completion_tokens=2_000)
```

You can also pass `cost_usd` directly when your provider already reports cost.

## Decorator

```python
from agent_budget import BudgetPolicy, budgeted


@budgeted(BudgetPolicy(max_total_tokens=10_000), name="support-agent")
def run_agent(question: str, budget):
    budget.record_llm_call("example-model", prompt_tokens=900, completion_tokens=120)
    return "done"
```

The decorator injects a `budget` keyword argument. If you do not want that, use `AgentBudget` directly.

## CLI

Check a JSON trace:

```bash
agent-budget check examples/traces/ok_run.json \
  --max-total-tokens 50000 \
  --max-cost-usd 1.00 \
  --max-tool-calls 20
```

From a clone:

```bash
PYTHONPATH=src python -m agent_budget check examples/traces/ok_run.json --max-total-tokens 50000
PYTHONPATH=src python -m unittest discover -s tests
```

## Trace Shape

```json
{
  "llm_calls": [
    {
      "model": "example-model",
      "prompt_tokens": 1200,
      "completion_tokens": 240,
      "cost_usd": 0.0031
    }
  ],
  "tool_calls": [
    {"name": "search_orders"}
  ],
  "iterations": 1,
  "retries": 0,
  "elapsed_seconds": 1.4
}
```

## Good First PRs

- OpenAI SDK helper
- LiteLLM callback helper
- LangChain callback handler
- LangGraph node wrapper
- CrewAI helper
- async context manager
- Prometheus/OpenTelemetry export
- GitHub Action wrapper
- richer trace importers

See [CONTRIBUTING.md](./CONTRIBUTING.md) and [docs/adapters.md](./docs/adapters.md).

## License

MIT
