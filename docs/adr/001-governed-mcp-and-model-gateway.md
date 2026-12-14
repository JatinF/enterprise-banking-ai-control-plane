# ADR-001: Governed MCP Execution & Classification-Aware Multi-LLM Gateway

## Status
Accepted

## Context
Regulated financial institutions cannot allow AI agents to execute arbitrary tools or route Restricted/Confidential financial data to unapproved external LLM endpoints, even during provider outages.

## Decision
1. All agent tool calls route through `GovernedMCPServer` with an explicit 12-tool allowlist, RBAC checks, and transactional single-use maker-checker approvals bound to a SHA-256 payload digest.
2. All LLM inference routes through `ModelGatewayRouter`, which enforces `DataClassification -> eligible_providers` on both primary selection and fallback.

## Consequences
- Zero unauthorized MCP executions or policy-violating fallbacks.
- Higher-risk operational actions pause cleanly for human approval instead of executing autonomously.
