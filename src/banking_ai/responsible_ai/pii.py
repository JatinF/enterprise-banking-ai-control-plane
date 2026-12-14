# language: Python 3.12, file: src/banking_ai/responsible_ai/pii.py
import re

PII_PATTERNS: dict[str, re.Pattern[str]] = {
    "ssn": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "email": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    "account_number": re.compile(r"\bACCT-\d{6,12}\b"),
    "card_number": re.compile(r"\b(?:\d{4}[-\s]?){3}\d{4}\b"),
    "phone": re.compile(r"\b\d{3}-\d{3}-\d{4}\b"),
}


def detect_pii(text: str) -> dict[str, list[str]]:
    findings: dict[str, list[str]] = {}
    for label, pattern in PII_PATTERNS.items():
        matches = pattern.findall(text)
        if matches:
            findings[label] = matches
    return findings


def redact_pii(text: str) -> tuple[str, dict[str, int]]:
    redacted = text
    counts: dict[str, int] = {}
    for label, pattern in PII_PATTERNS.items():
        redacted, count = pattern.subn(f"[REDACTED_{label.upper()}]", redacted)
        if count > 0:
            counts[label] = count
    return redacted, counts
