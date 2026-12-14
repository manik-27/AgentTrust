from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.tokens import verify_access_token

bearer_scheme = HTTPBearer()


def get_current_agent(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
):
    try:
        payload = verify_access_token(credentials.credentials)
        agent_id = payload.get("sub")
        scopes = payload.get("scopes", [])

        if not agent_id or not isinstance(scopes, list):
            raise ValueError("Invalid token claims")

        return {"agent_id": agent_id, "scopes": scopes}

    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        )


def require_scope(required_scope: str):
    def scope_checker(agent=Depends(get_current_agent)):
        if required_scope not in agent["scopes"]:
            raise HTTPException(
                status_code=403,
                detail="Insufficient permissions",
            )
        return agent

    return scope_checker
