# Policies

A `BudgetPolicy` is just a set of optional limits.

```python
BudgetPolicy(
    max_cost_usd=1.00,
    max_total_tokens=100_000,
    max_llm_calls=20,
    max_tool_calls=50,
    max_iterations=10,
    max_retries=3,
    max_elapsed_seconds=60,
)
```

Only set limits you care about. Unset limits are ignored.

## Where To Start

For local development:

- cap total tokens
- cap LLM calls
- cap tool calls

For demos:

- cap cost
- cap elapsed time
- cap retries

For production:

- combine Agent Budget with provider-side spending controls
- use read-only credentials for data tools
- emit budget snapshots to your existing observability stack

