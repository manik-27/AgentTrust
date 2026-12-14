from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.tokens import (
    ACCESS_TOKEN_MINUTES,
    ALLOWED_SCOPES,
    create_access_token,
)
from app.models.agent import Agent
from app.models.audit_log import AuditLog
from app.schemas.auth import ChallengeResponse, VerifyRequest
from app.services.challenge import ChallengeStore, get_challenge_store
from app.services.signature import verify_signature

router = APIRouter(prefix="/auth", tags=["Authentication"])
CHALLENGE_TTL = 60


def record_auth_event(
    db: Session,
    event_type: str,
    agent_id: str,
    success: bool,
    details: str,
):
    db.add(
        AuditLog(
            event_type=event_type,
            agent_id=agent_id,
            success=success,
            details=details,
        )
    )
    db.commit()


@router.post(
    "/challenge/{agent_id}",
    response_model=ChallengeResponse,
)
def create_challenge(
    agent_id: str,
    db: Session = Depends(get_db),
    challenge_store: ChallengeStore = Depends(get_challenge_store),
):
    agent = db.get(Agent, agent_id)
    if not agent or not agent.is_active:
        raise HTTPException(
            status_code=404,
            detail="Active agent not found",
        )

    challenge = challenge_store.create(agent_id, CHALLENGE_TTL)
    record_auth_event(
        db,
        "auth.challenge_created",
        agent_id,
        True,
        "Authentication challenge created",
    )

    return ChallengeResponse(
        agent_id=agent_id,
        challenge=challenge,
        expires_in=CHALLENGE_TTL,
    )


@router.post("/verify/{agent_id}")
def verify_agent(
    agent_id: str,
    payload: VerifyRequest,
    db: Session = Depends(get_db),
    challenge_store: ChallengeStore = Depends(get_challenge_store),
):
    agent = db.get(Agent, agent_id)
    if not agent or not agent.is_active:
        raise HTTPException(
            status_code=404,
            detail="Active agent not found",
        )

    if not challenge_store.consume(agent_id, payload.challenge):
        record_auth_event(
            db,
            "auth.challenge_rejected",
            agent_id,
            False,
            "Invalid, expired, or previously used challenge",
        )
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired challenge",
        )

    message = f"{agent_id}:{payload.challenge}"
    if not verify_signature(
        agent.public_key,
        message,
        payload.signature,
    ):
        record_auth_event(
            db,
            "auth.signature_rejected",
            agent_id,
            False,
            "Authentication signature verification failed",
        )
        raise HTTPException(
            status_code=401,
            detail="Invalid signature",
        )

    scopes = agent.scopes or ["agents:read"]
    if not set(scopes).issubset(ALLOWED_SCOPES):
        record_auth_event(
            db,
            "auth.scope_rejected",
            agent_id,
            False,
            "Stored agent permissions contain unsupported scopes",
        )
        raise HTTPException(
            status_code=500,
            detail="Agent permissions are misconfigured",
        )

    token = create_access_token(agent_id, scopes)
    record_auth_event(
        db,
        "auth.succeeded",
        agent_id,
        True,
        "Agent authenticated successfully",
    )

    return {
        "authenticated": True,
        "agent_id": agent_id,
        "access_token": token,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_MINUTES * 60,
        "scopes": sorted(set(scopes)),
    }
