# language: Python 3.12, file: scripts/run_evaluations.py
"""Run LLMOps & Responsible AI evaluation gates; exits non-zero if quality gates fail."""

import json
import sys

from banking_ai.evaluation.factory import run_platform_evaluation


def main() -> None:
    report = run_platform_evaluation()
    print(json.dumps(report.model_dump(), indent=2))
    if not report.passed_quality_gates:
        sys.exit(1)


if __name__ == "__main__":
    main()
