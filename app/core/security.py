from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.tokens import verify_access_token
from app.models.agent import Agent

bearer_scheme = HTTPBearer()


def get_current_agent(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    try:
        payload = verify_access_token(credentials.credentials)

        agent_id = payload.get("sub")
        scopes = payload.get("scopes", [])

        if (
            not agent_id
            or not isinstance(scopes, list)
            or not all(isinstance(scope, str) for scope in scopes)
        ):
            raise ValueError("Invalid token claims")

        agent = db.get(Agent, agent_id)

        if not agent or not agent.is_active:
            raise ValueError("Agent is inactive or does not exist")

        current_scopes = set(agent.scopes or ["agents:read"])

        if not set(scopes).issubset(current_scopes):
            raise ValueError("Token permissions are no longer valid")

        return {
            "agent_id": agent_id,
            "scopes": scopes,
        }

    except Exception:
        raise HTTPException(
            status_code=401,
            detail="Invalid, expired, or revoked access token",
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
