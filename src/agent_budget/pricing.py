from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping


@dataclass(frozen=True)
class ModelPrice:
    prompt_usd_per_1m: float
    completion_usd_per_1m: float

    def estimate(self, *, prompt_tokens: int = 0, completion_tokens: int = 0) -> float:
        prompt_cost = (prompt_tokens / 1_000_000) * self.prompt_usd_per_1m
        completion_cost = (completion_tokens / 1_000_000) * self.completion_usd_per_1m
        return prompt_cost + completion_cost


class PricingCatalog:
    def __init__(self, prices: Mapping[str, ModelPrice] | None = None):
        self._prices = dict(prices or {})

    @classmethod
    def from_dict(cls, data: Mapping[str, Mapping[str, Any]]) -> "PricingCatalog":
        prices = {}
        for model, item in data.items():
            prices[str(model)] = ModelPrice(
                prompt_usd_per_1m=float(item.get("prompt_usd_per_1m", item.get("input_usd_per_1m", 0.0))),
                completion_usd_per_1m=float(item.get("completion_usd_per_1m", item.get("output_usd_per_1m", 0.0))),
            )
        return cls(prices)

    def estimate(self, model: str | None, *, prompt_tokens: int = 0, completion_tokens: int = 0) -> float | None:
        if not model:
            return None
        price = self._prices.get(model)
        if price is None:
            return None
        return price.estimate(prompt_tokens=prompt_tokens, completion_tokens=completion_tokens)

    def to_dict(self) -> dict[str, dict[str, float]]:
        return {
            model: {
                "prompt_usd_per_1m": price.prompt_usd_per_1m,
                "completion_usd_per_1m": price.completion_usd_per_1m,
            }
            for model, price in sorted(self._prices.items())
        }

