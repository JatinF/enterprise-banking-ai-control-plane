# Security Policy

## Reporting a Vulnerability
Report security vulnerabilities privately to the repository maintainers via GitHub Security Advisories. Do not open public issues for unpatched security findings.

## Security Controls Enforced in Code
- **Authentication**: Microsoft Entra ID RS256 JWKS validation in non-local environments; dev token endpoint strictly disabled outside `APP_ENV=local`.
- **Authorization**: Role-Based Access Control (RBAC) + document-level classification enforcement + tenant isolation.
- **Maker-Checker HITL Approvals**: Bound to tenant, requester, action, SHA-256 payload digest, expiration, and single-use consumption; self-approval is blocked.
- **Auditability**: SHA-256 hash-chained tamper-evident audit trail.
- **Data Classification**: Restricted/Confidential data prohibited from routing or falling back to non-enterprise external LLM providers.
