# Threat Model — Enterprise Banking AI Control Plane

| Threat | Attack Vector | Control / Mitigation | Verification |
|---|---|---|---|
| Prompt Injection | Malicious instruction in chat or document | Instruction/data separation + regex/policy guardrail (`guardrails.py`) | `test_prompt_injection_blocked` |
| Unauthorized Retrieval | Low-privilege user querying Confidential docs | Tenant + classification + role ACL filtering in `HybridRAGIndex` | `test_rag_acl_and_abstention` |
| Excessive Agent Permissions | Agent invoking unapproved or unknown MCP tool | Allowlisted 12-tool registry + RBAC + HITL approval gate | `test_unauthorized_mcp_execution_rejected` |
| Approval Replay / Tampering | Reusing an approval ID or altering payload | Single-use `consumed` flag + SHA-256 payload digest binding + maker-checker | `test_self_approval_and_payload_tampering_rejected` |
| Sensitive Data Exfiltration | Restricted data falling back to external LLM | Policy-enforced provider allowlist; fallback blocked if ineligible | `test_restricted_data_never_falls_back_to_ineligible_provider` |
