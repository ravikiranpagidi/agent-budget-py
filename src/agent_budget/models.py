from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class BudgetPolicy:
    max_cost_usd: float | None = None
    max_prompt_tokens: int | None = None
    max_completion_tokens: int | None = None
    max_total_tokens: int | None = None
    max_llm_calls: int | None = None
    max_tool_calls: int | None = None
    max_iterations: int | None = None
    max_retries: int | None = None
    max_elapsed_seconds: float | None = None


@dataclass
class BudgetUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0
    llm_calls: int = 0
    tool_calls: int = 0
    iterations: int = 0
    retries: int = 0
    elapsed_seconds: float = 0.0

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens

    def to_dict(self) -> dict[str, Any]:
        return {
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
            "cost_usd": round(self.cost_usd, 10),
            "llm_calls": self.llm_calls,
            "tool_calls": self.tool_calls,
            "iterations": self.iterations,
            "retries": self.retries,
            "elapsed_seconds": round(self.elapsed_seconds, 6),
        }


@dataclass(frozen=True)
class BudgetEvent:
    kind: str
    name: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)
    recorded_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "name": self.name,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "cost_usd": round(self.cost_usd, 10),
            "metadata": self.metadata,
            "recorded_at": self.recorded_at,
        }


@dataclass(frozen=True)
class BudgetViolation:
    code: str
    message: str
    limit: float | int
    observed: float | int
    recommendation: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "limit": self.limit,
            "observed": self.observed,
            "recommendation": self.recommendation,
        }


@dataclass(frozen=True)
class BudgetSnapshot:
    name: str
    policy: BudgetPolicy
    usage: BudgetUsage
    violations: tuple[BudgetViolation, ...]
    events: tuple[BudgetEvent, ...]

    @property
    def passed(self) -> bool:
        return not self.violations

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "passed": self.passed,
            "policy": self.policy.__dict__,
            "usage": self.usage.to_dict(),
            "violations": [item.to_dict() for item in self.violations],
            "events": [item.to_dict() for item in self.events],
        }

