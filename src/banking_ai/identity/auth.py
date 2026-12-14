# language: Python 3.12, file: src/banking_ai/identity/auth.py
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from pydantic import BaseModel, Field

from banking_ai.configuration.settings import get_settings
from banking_ai.core.enums import Role
from banking_ai.core.exceptions import AuthenticationError


class Principal(BaseModel):
    subject: str
    tenant_id: str
    roles: list[Role] = Field(default_factory=list)
    email: str | None = None
    scopes: list[str] = Field(default_factory=list)


def create_access_token(
    subject: str,
    tenant_id: str,
    roles: list[Role],
    email: str | None = None,
    expires_minutes: int = 60,
) -> str:
    settings = get_settings()
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": subject,
        "tid": tenant_id,
        "roles": [r.value for r in roles],
        "email": email,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=expires_minutes)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> Principal:
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError as exc:
        raise AuthenticationError(f"Invalid or expired token: {exc}") from exc

    raw_roles = payload.get("roles", [])
    try:
        roles = [Role(r) for r in raw_roles]
    except ValueError as exc:
        raise AuthenticationError(f"Unknown role in token: {exc}") from exc

    return Principal(
        subject=str(payload["sub"]),
        tenant_id=str(payload.get("tid", settings.default_tenant_id)),
        roles=roles,
        email=payload.get("email"),
        scopes=payload.get("scopes", []),
    )
