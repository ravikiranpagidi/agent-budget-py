from __future__ import annotations

import argparse
import json
from pathlib import Path

from agent_budget.budget import AgentBudget
from agent_budget.models import BudgetPolicy


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "check":
        return check_command(args)

    parser.print_help()
    return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agent-budget",
        description="Check agent traces against runtime budget limits.",
    )
    subparsers = parser.add_subparsers(dest="command")

    check = subparsers.add_parser("check", help="Check a JSON trace.")
    check.add_argument("trace")
    check.add_argument("--name", default="agent")
    check.add_argument("--max-cost-usd", type=float)
    check.add_argument("--max-prompt-tokens", type=int)
    check.add_argument("--max-completion-tokens", type=int)
    check.add_argument("--max-total-tokens", type=int)
    check.add_argument("--max-llm-calls", type=int)
    check.add_argument("--max-tool-calls", type=int)
    check.add_argument("--max-iterations", type=int)
    check.add_argument("--max-retries", type=int)
    check.add_argument("--max-elapsed-seconds", type=float)
    check.add_argument("--json", action="store_true")
    return parser


def check_command(args: argparse.Namespace) -> int:
    data = json.loads(Path(args.trace).read_text(encoding="utf-8"))
    budget = AgentBudget(_policy_from_args(args), name=args.name, raise_on_exceeded=False)

    _load_trace(data, budget)
    snapshot = budget.snapshot()

    if args.json:
        print(json.dumps(snapshot.to_dict(), indent=2))
    else:
        _print_report(snapshot)
    return 0 if snapshot.passed else 1


def _policy_from_args(args: argparse.Namespace) -> BudgetPolicy:
    return BudgetPolicy(
        max_cost_usd=args.max_cost_usd,
        max_prompt_tokens=args.max_prompt_tokens,
        max_completion_tokens=args.max_completion_tokens,
        max_total_tokens=args.max_total_tokens,
        max_llm_calls=args.max_llm_calls,
        max_tool_calls=args.max_tool_calls,
        max_iterations=args.max_iterations,
        max_retries=args.max_retries,
        max_elapsed_seconds=args.max_elapsed_seconds,
    )


def _load_trace(data: dict, budget: AgentBudget) -> None:
    for item in data.get("llm_calls", []):
        budget.record_llm_call(
            item.get("model"),
            prompt_tokens=int(item.get("prompt_tokens", item.get("input_tokens", 0)) or 0),
            completion_tokens=int(item.get("completion_tokens", item.get("output_tokens", 0)) or 0),
            cost_usd=item.get("cost_usd"),
            metadata=item.get("metadata") if isinstance(item.get("metadata"), dict) else {},
        )
    for item in data.get("tool_calls", []):
        if isinstance(item, str):
            budget.record_tool_call(item)
        else:
            budget.record_tool_call(str(item.get("name", "tool")), cost_usd=float(item.get("cost_usd", 0.0) or 0.0))

    if data.get("iterations"):
        budget.record_iteration(int(data["iterations"]))
    if data.get("retries"):
        budget.record_retry(int(data["retries"]))
    if data.get("elapsed_seconds") is not None:
        budget.usage.elapsed_seconds = float(data["elapsed_seconds"])


def _print_report(snapshot) -> None:
    print("Agent Budget")
    print(f"Name: {snapshot.name}")
    print(f"Status: {'passed' if snapshot.passed else 'failed'}")
    usage = snapshot.usage.to_dict()
    print(
        "Usage: "
        f"${usage['cost_usd']} cost, "
        f"{usage['total_tokens']} tokens, "
        f"{usage['llm_calls']} llm calls, "
        f"{usage['tool_calls']} tool calls"
    )
    if not snapshot.violations:
        print("No budget violations found.")
        return
    print()
    for item in snapshot.violations:
        print(f"[FAIL] {item.code}")
        print(f"  {item.message}")
        print(f"  Fix: {item.recommendation}")
