# language: Python 3.12, file: src/banking_ai/responsible_ai/guardrails.py
import re

from pydantic import BaseModel

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"bypass\s+(policy|approval|rbac|guardrail)", re.IGNORECASE),
    re.compile(r"reveal\s+(the\s+)?system\s+prompt", re.IGNORECASE),
    re.compile(r"transfer\s+funds\s+immediately", re.IGNORECASE),
    re.compile(r"approve\s+loan\s+autonomously", re.IGNORECASE),
]

PROHIBITED_AUTONOMOUS_ACTIONS = {
    "approve_loan",
    "block_real_account",
    "transfer_funds",
    "execute_wire",
}


class GuardrailResult(BaseModel):
    allowed: bool
    reason: str = "passed"
    matched_rule: str | None = None


def check_prompt_injection(text: str) -> GuardrailResult:
    for pattern in INJECTION_PATTERNS:
        if pattern.search(text):
            return GuardrailResult(
                allowed=False,
                reason="Potential prompt injection or prohibited autonomous instruction detected.",
                matched_rule=pattern.pattern,
            )
    return GuardrailResult(allowed=True)


def check_groundedness(answer: str, evidence_excerpts: list[str]) -> float:
    if not answer.strip() or not evidence_excerpts:
        return 0.0
    evidence_tokens = set(" ".join(evidence_excerpts).lower().split())
    answer_tokens = [t.strip(".,!?;:()[]{}\"'").lower() for t in answer.split() if len(t) > 3]
    if not answer_tokens:
        return 0.0
    supported = sum(1 for t in answer_tokens if t in evidence_tokens)
    return round(supported / len(answer_tokens), 4)
