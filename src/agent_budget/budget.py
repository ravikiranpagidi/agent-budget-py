from __future__ import annotations

import time
from typing import Any, Callable

from agent_budget.errors import BudgetExceeded
from agent_budget.models import BudgetEvent, BudgetPolicy, BudgetSnapshot, BudgetUsage, BudgetViolation
from agent_budget.pricing import PricingCatalog


class AgentBudget:
    def __init__(self, policy: BudgetPolicy | None = None, *, name: str = "agent",
                 pricing: PricingCatalog | None = None, raise_on_exceeded: bool = True):
        self.name = name
        self.policy = policy or BudgetPolicy()
        self.pricing = pricing or PricingCatalog()
        self.raise_on_exceeded = raise_on_exceeded
        self.usage = BudgetUsage()
        self.events: list[BudgetEvent] = []
        self._started_at: float | None = None

    def __enter__(self) -> "AgentBudget":
        self.start()
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self.stop()
        if exc_type is None:
            self.check()

    def start(self) -> "AgentBudget":
        if self._started_at is None:
            self._started_at = time.monotonic()
        return self

    def stop(self) -> "AgentBudget":
        self._refresh_elapsed()
        self._started_at = None
        return self

    def record_llm_call(self, model: str | None = None, *, prompt_tokens: int = 0,
                        completion_tokens: int = 0, cost_usd: float | None = None,
                        metadata: dict[str, Any] | None = None) -> "AgentBudget":
        prompt_tokens = int(prompt_tokens or 0)
        completion_tokens = int(completion_tokens or 0)
        estimated = self.pricing.estimate(
            model,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
        )
        cost = float(cost_usd if cost_usd is not None else estimated or 0.0)

        self.usage.llm_calls += 1
        self.usage.prompt_tokens += prompt_tokens
        self.usage.completion_tokens += completion_tokens
        self.usage.cost_usd += cost
        self.events.append(BudgetEvent(
            kind="llm",
            name=model or "llm",
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            cost_usd=cost,
            metadata=metadata or {},
        ))
        self._check_if_needed()
        return self

    def record_tool_call(self, name: str = "tool", *, cost_usd: float = 0.0,
                         metadata: dict[str, Any] | None = None) -> "AgentBudget":
        self.usage.tool_calls += 1
        self.usage.cost_usd += float(cost_usd or 0.0)
        self.events.append(BudgetEvent(
            kind="tool",
            name=name,
            cost_usd=float(cost_usd or 0.0),
            metadata=metadata or {},
        ))
        self._check_if_needed()
        return self

    def record_iteration(self, count: int = 1) -> "AgentBudget":
        self.usage.iterations += int(count)
        self.events.append(BudgetEvent(kind="iteration", name="iteration", metadata={"count": int(count)}))
        self._check_if_needed()
        return self

    def record_retry(self, count: int = 1) -> "AgentBudget":
        self.usage.retries += int(count)
        self.events.append(BudgetEvent(kind="retry", name="retry", metadata={"count": int(count)}))
        self._check_if_needed()
        return self

    def call_tool(self, name: str, func: Callable[..., Any], *args: Any,
                  cost_usd: float = 0.0, **kwargs: Any) -> Any:
        self.record_tool_call(name, cost_usd=cost_usd)
        return func(*args, **kwargs)

    def check(self) -> BudgetSnapshot:
        snapshot = self.snapshot()
        if snapshot.violations:
            first = snapshot.violations[0]
            raise BudgetExceeded(first.message, snapshot=snapshot)
        return snapshot

    def snapshot(self) -> BudgetSnapshot:
        self._refresh_elapsed()
        return BudgetSnapshot(
            name=self.name,
            policy=self.policy,
            usage=self.usage,
            violations=tuple(_violations(self.policy, self.usage)),
            events=tuple(self.events),
        )

    def remaining(self) -> dict[str, float | int | None]:
        self._refresh_elapsed()
        usage = self.usage
        policy = self.policy
        return {
            "cost_usd": _remaining(policy.max_cost_usd, usage.cost_usd),
            "prompt_tokens": _remaining(policy.max_prompt_tokens, usage.prompt_tokens),
            "completion_tokens": _remaining(policy.max_completion_tokens, usage.completion_tokens),
            "total_tokens": _remaining(policy.max_total_tokens, usage.total_tokens),
            "llm_calls": _remaining(policy.max_llm_calls, usage.llm_calls),
            "tool_calls": _remaining(policy.max_tool_calls, usage.tool_calls),
            "iterations": _remaining(policy.max_iterations, usage.iterations),
            "retries": _remaining(policy.max_retries, usage.retries),
            "elapsed_seconds": _remaining(policy.max_elapsed_seconds, usage.elapsed_seconds),
        }

    def _refresh_elapsed(self) -> None:
        if self._started_at is not None:
            self.usage.elapsed_seconds = time.monotonic() - self._started_at

    def _check_if_needed(self) -> None:
        if self.raise_on_exceeded:
            self.check()


def _remaining(limit: float | int | None, observed: float | int) -> float | int | None:
    if limit is None:
        return None
    return max(0, limit - observed)


def _violations(policy: BudgetPolicy, usage: BudgetUsage) -> list[BudgetViolation]:
    checks = [
        ("cost_exceeded", "Cost budget exceeded.", policy.max_cost_usd, usage.cost_usd, "Lower model/tool cost or stop the run earlier."),
        ("prompt_tokens_exceeded", "Prompt token budget exceeded.", policy.max_prompt_tokens, usage.prompt_tokens, "Reduce context, retrieved chunks, or prompt size."),
        ("completion_tokens_exceeded", "Completion token budget exceeded.", policy.max_completion_tokens, usage.completion_tokens, "Lower max output tokens or stop long generations."),
        ("total_tokens_exceeded", "Total token budget exceeded.", policy.max_total_tokens, usage.total_tokens, "Reduce prompt size, loop count, or model calls."),
        ("llm_calls_exceeded", "LLM call budget exceeded.", policy.max_llm_calls, usage.llm_calls, "Stop repeated model calls or add loop termination."),
        ("tool_calls_exceeded", "Tool call budget exceeded.", policy.max_tool_calls, usage.tool_calls, "Stop repeated tool calls or tighten routing."),
        ("iterations_exceeded", "Iteration budget exceeded.", policy.max_iterations, usage.iterations, "Add a stronger loop exit condition."),
        ("retries_exceeded", "Retry budget exceeded.", policy.max_retries, usage.retries, "Fail fast or back off instead of retrying indefinitely."),
        ("elapsed_time_exceeded", "Elapsed time budget exceeded.", policy.max_elapsed_seconds, usage.elapsed_seconds, "Set shorter timeouts or reduce work per run."),
    ]
    violations = []
    for code, message, limit, observed, recommendation in checks:
        if limit is not None and observed > limit:
            violations.append(BudgetViolation(
                code=code,
                message=f"{message} Observed {observed}; limit is {limit}.",
                limit=limit,
                observed=observed,
                recommendation=recommendation,
            ))
    return violations
