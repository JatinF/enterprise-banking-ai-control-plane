# Contributing

## Checks

CI runs these commands, among others. Run them before you open a pull request:

```bash
python -m pip install -e ".[dev]"
ruff check src apps tests scripts
python -m pytest tests/ --cov=src/banking_ai --cov-fail-under=80
```

## Changes

- Keep a pull request to one change, and add a test for new behavior.
- Report only results you ran. Say which command produced a number, and mark anything that was not run.
- Do not commit secrets, customer data or real personal data.
