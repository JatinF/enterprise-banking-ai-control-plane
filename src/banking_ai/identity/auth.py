# language: Python 3.12, file: src/banking_ai/identity/auth.py
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from jwt import PyJWKClient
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
    auth_provider: str = "local_jwt"


def create_access_token(
    subject: str,
    tenant_id: str,
    roles: list[Role],
    email: str | None = None,
    expires_minutes: int = 60,
) -> str:
    settings = get_settings()
    if settings.app_env != "local" or not settings.enable_dev_auth:
        raise AuthenticationError("Local token issuance is disabled outside local development")
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": subject,
        "tid": tenant_id,
        "roles": [r.value for r in roles],
        "email": email,
        "iss": "local-dev-banking-ai",
        "aud": "enterprise-banking-ai-control-plane",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=expires_minutes)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_entra_token(token: str) -> Principal:
    """Validate a Microsoft Entra ID RS256 JWT against JWKS, issuer, audience, and expiration."""
    settings = get_settings()
    if not settings.entra_jwks_url or not settings.entra_audience or not settings.entra_issuer:
        raise AuthenticationError("Microsoft Entra ID validation is not configured")
    try:
        jwk_client = PyJWKClient(settings.entra_jwks_url)
        signing_key = jwk_client.get_signing_key_from_jwt(token)
        payload = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            audience=settings.entra_audience,
            issuer=settings.entra_issuer,
            options={"require": ["exp", "iss", "aud", "sub"]},
        )
    except jwt.PyJWTError as exc:
        raise AuthenticationError(f"Entra ID token validation failed: {exc}") from exc

    return _principal_from_claims(payload, auth_provider="microsoft_entra_id")


def decode_access_token(token: str) -> Principal:
    settings = get_settings()
    if settings.entra_jwks_url and settings.app_env != "local":
        return decode_entra_token(token)

    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            audience="enterprise-banking-ai-control-plane",
            options={"require": ["exp", "sub"]},
        )
    except jwt.PyJWTError as exc:
        raise AuthenticationError(f"Invalid or expired token: {exc}") from exc

    return _principal_from_claims(payload, auth_provider="local_jwt")


def _principal_from_claims(payload: dict[str, Any], *, auth_provider: str) -> Principal:
    settings = get_settings()
    raw_roles = payload.get("roles", [])
    try:
        roles = [Role(r) for r in raw_roles]
    except ValueError as exc:
        raise AuthenticationError(f"Unknown role in token: {exc}") from exc

    return Principal(
        subject=str(payload["sub"]),
        tenant_id=str(payload.get("tid", settings.default_tenant_id)),
        roles=roles,
        email=payload.get("email") or payload.get("preferred_username"),
        scopes=payload.get("scp", "").split() if isinstance(payload.get("scp"), str) else payload.get("scopes", []),
        auth_provider=auth_provider,
    )
