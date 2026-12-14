# language: Python 3.12, file: src/banking_ai/authorization/rbac.py
from collections.abc import Iterable

from banking_ai.core.enums import DataClassification, Role
from banking_ai.core.exceptions import AuthorizationError
from banking_ai.identity.auth import Principal

ROLE_PERMISSIONS: dict[Role, set[str]] = {
    Role.EMPLOYEE: {"chat:use", "search:read", "documents:read"},
    Role.OPERATIONS: {
        "chat:use",
        "search:read",
        "documents:read",
        "documents:process",
        "agents:run",
        "approvals:request",
    },
    Role.RISK_ANALYST: {
        "chat:use",
        "search:read",
        "fraud:score",
        "agents:run",
        "models:read",
        "approvals:request",
        "evaluations:run",
    },
    Role.COMPLIANCE_OFFICER: {
        "chat:use",
        "search:read",
        "documents:read",
        "agents:run",
        "models:read",
        "audit:read",
        "approvals:decide",
        "governance:read",
    },
    Role.MODEL_VALIDATOR: {
        "models:read",
        "models:validate",
        "evaluations:run",
        "audit:read",
        "approvals:decide",
        "governance:read",
    },
    Role.PLATFORM_ADMIN: {"*"},
}

ROLE_MAX_CLASSIFICATION: dict[Role, DataClassification] = {
    Role.EMPLOYEE: DataClassification.INTERNAL,
    Role.OPERATIONS: DataClassification.CONFIDENTIAL,
    Role.RISK_ANALYST: DataClassification.CONFIDENTIAL,
    Role.COMPLIANCE_OFFICER: DataClassification.RESTRICTED,
    Role.MODEL_VALIDATOR: DataClassification.RESTRICTED,
    Role.PLATFORM_ADMIN: DataClassification.RESTRICTED,
}

CLASSIFICATION_ORDER: dict[DataClassification, int] = {
    DataClassification.PUBLIC: 0,
    DataClassification.INTERNAL: 1,
    DataClassification.CONFIDENTIAL: 2,
    DataClassification.RESTRICTED: 3,
}


def has_permission(principal: Principal, permission: str) -> bool:
    for role in principal.roles:
        perms = ROLE_PERMISSIONS.get(role, set())
        if "*" in perms or permission in perms:
            return True
    return False


def require_permission(principal: Principal, permission: str) -> None:
    if not has_permission(principal, permission):
        raise AuthorizationError(f"Principal '{principal.subject}' lacks permission '{permission}'")


def require_any_role(principal: Principal, allowed_roles: Iterable[Role]) -> None:
    allowed = set(allowed_roles)
    if Role.PLATFORM_ADMIN in principal.roles:
        return
    if not (set(principal.roles) & allowed):
        raise AuthorizationError(
            f"Principal '{principal.subject}' requires one of {[r.value for r in allowed]}"
        )


def can_access_classification(principal: Principal, classification: DataClassification) -> bool:
    if not principal.roles:
        return classification == DataClassification.PUBLIC
    max_level = max(
        CLASSIFICATION_ORDER[ROLE_MAX_CLASSIFICATION[role]] for role in principal.roles
    )
    return CLASSIFICATION_ORDER[classification] <= max_level
