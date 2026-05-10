from __future__ import annotations

from collections.abc import Callable
from functools import wraps
from typing import Any

from agent_budget.budget import AgentBudget
from agent_budget.models import BudgetPolicy
from agent_budget.pricing import PricingCatalog


def budgeted(policy: BudgetPolicy, *, name: str = "agent", budget_arg: str = "budget",
             pricing: PricingCatalog | None = None) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            with AgentBudget(policy, name=name, pricing=pricing) as budget:
                kwargs.setdefault(budget_arg, budget)
                return func(*args, **kwargs)
        return wrapper
    return decorator

