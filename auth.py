import time
from typing import Optional

import jwt
from fastapi import Depends, Header, HTTPException

from config import JWT_ALGORITHM, JWT_SECRET


# VULN: no-token-expiration — tokens are minted with no "exp" claim, so they
# are valid forever once issued.
def create_token(user_id: int, role: str) -> str:
    payload = {"sub": user_id, "role": role, "iat": int(time.time())}
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    # The signature is verified against the configured secret and a fixed
    # algorithm allow-list, which rejects forged and "alg": "none" tokens.
    # "verify_sub" is disabled only because tokens carry an integer "sub".
    try:
        return jwt.decode(
            token,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM],
            options={"verify_sub": False},
        )
    except Exception:
        return {}


def get_current_user(authorization: Optional[str] = Header(None)) -> dict:
    """Authenticate the request from a Bearer token and return its claims."""
    unauthorized = HTTPException(
        status_code=401,
        detail="Not authenticated",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not authorization:
        raise unauthorized
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise unauthorized
    claims = decode_token(token.strip())
    try:
        claims["sub"] = int(claims.get("sub"))
    except (TypeError, ValueError):
        raise unauthorized
    return claims


def require_admin(user: dict = Depends(get_current_user)) -> dict:
    """Authorize only callers whose verified token carries the admin role."""
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Forbidden")
    return user
