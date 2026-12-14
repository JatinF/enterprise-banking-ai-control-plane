# language: Python 3.12, file: apps/api/dependencies.py
from fastapi import Header

from banking_ai.core.exceptions import AuthenticationError
from banking_ai.identity.auth import Principal, decode_access_token


def get_current_principal(authorization: str | None = Header(default=None)) -> Principal:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise AuthenticationError("Missing or malformed Bearer token")
    token = authorization.split(" ", 1)[1].strip()
    return decode_access_token(token)
