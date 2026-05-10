# Contributing

Thanks for checking out Agent Budget.

This project should stay boring. A budget guard is only useful if people can read the code, trust the counters, and understand the failure.

Good contributions:

1. Add a tiny adapter for a real SDK or framework.
2. Improve an error message.
3. Add a trace importer.
4. Add an export format for monitoring or CI.

## Local Setup

```bash
python -m pip install -e .
PYTHONPATH=src python -m unittest discover -s tests
PYTHONPATH=src python -m agent_budget check examples/traces/ok_run.json --max-total-tokens 50000
```

The core package has no runtime dependencies. Please keep it that way unless a dependency clearly earns its place.

## Project Layout

```text
src/agent_budget/budget.py      Runtime guard and recording API
src/agent_budget/models.py      Policy, usage, event, and violation types
src/agent_budget/pricing.py     Bring-your-own pricing catalog
src/agent_budget/decorators.py  budgeted decorator
src/agent_budget/cli.py         JSON trace checker
tests/                          unittest suite
examples/                       Small traces and usage
docs/                           Notes for contributors
```

## Style

- Keep APIs explicit.
- Do not hard-code provider prices in the core.
- Prefer readable JSON over clever serialization.
- Add tests for every new limit or adapter.
- Make failures actionable.

## Pull Request Checklist

- [ ] I added or updated tests.
- [ ] I ran `PYTHONPATH=src python -m unittest discover -s tests`.
- [ ] I updated docs or examples when behavior changed.
- [ ] New pricing examples are clearly examples, not live price claims.

