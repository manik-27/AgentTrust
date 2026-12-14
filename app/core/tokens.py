from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import settings

ALGORITHM = "HS256"
ACCESS_TOKEN_MINUTES = 15

ALLOWED_SCOPES = {
    "agents:read",
    "agents:write",
    "agents:execute",
}


def create_access_token(agent_id: str, scopes: list[str]) -> str:
    invalid_scopes = set(scopes) - ALLOWED_SCOPES

    if invalid_scopes:
        raise ValueError("Unsupported token scope")

    now = datetime.now(timezone.utc)

    payload = {
        "sub": agent_id,
        "scopes": sorted(set(scopes)),
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_MINUTES),
    }

    return jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=ALGORITHM,
    )


def verify_access_token(token: str) -> dict:
    return jwt.decode(
        token,
        settings.SECRET_KEY,
        algorithms=[ALGORITHM],
    )
