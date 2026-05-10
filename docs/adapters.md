# Adapter Notes

The core library expects explicit usage records. Adapters should translate framework events into those records.

Useful adapter points:

- after an LLM call returns token usage
- before or after a tool call runs
- at the start of each agent loop iteration
- when a retry happens
- when provider billing metadata is available

## OpenAI Sketch

```python
response = client.responses.create(...)
budget.record_llm_call(
    model=response.model,
    prompt_tokens=response.usage.input_tokens,
    completion_tokens=response.usage.output_tokens,
)
```

## LiteLLM Sketch

LiteLLM often returns usage in an OpenAI-like shape. A helper can extract model, input tokens, output tokens, and provider-reported cost when present.

## LangGraph Sketch

Wrap each node or graph loop:

```python
budget.record_iteration()
result = node(state)
```

Tool nodes should call `record_tool_call`.

## Adapter Rules

- Keep framework imports optional.
- Do not hard-code current provider prices.
- Add a tiny fixture that runs offline.
- Preserve provider-reported cost when it exists.

