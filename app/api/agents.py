from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.admin import require_admin
from app.core.database import get_db
from app.models.agent import Agent
from app.models.audit_log import AuditLog
from app.schemas.agent import AgentCreate, AgentResponse, AgentScopesUpdate

router = APIRouter(
    prefix="/agents",
    tags=["Agents"],
)


@router.post(
    "/",
    response_model=AgentResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
def register_agent(
    payload: AgentCreate,
    db: Session = Depends(get_db),
):
    existing = db.scalar(
        select(Agent).where(Agent.name == payload.name)
    )

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An agent with this name already exists.",
        )

    agent = Agent(**payload.model_dump())
    db.add(agent)
    db.flush()

    db.add(
        AuditLog(
            event_type="agent.registered",
            agent_id=agent.id,
            success=True,
            details="Agent registered successfully",
        )
    )

    db.commit()
    db.refresh(agent)
    return agent


@router.get(
    "/",
    response_model=list[AgentResponse],
    dependencies=[Depends(require_admin)],
)
def list_agents(db: Session = Depends(get_db)):
    return db.scalars(
        select(Agent).order_by(Agent.created_at.desc())
    ).all()


@router.get(
    "/{agent_id}",
    response_model=AgentResponse,
    dependencies=[Depends(require_admin)],
)
def get_agent(
    agent_id: str,
    db: Session = Depends(get_db),
):
    agent = db.get(Agent, agent_id)

    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found.",
        )

    return agent


@router.delete(
    "/{agent_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_admin)],
)
def deactivate_agent(
    agent_id: str,
    db: Session = Depends(get_db),
):
    agent = db.get(Agent, agent_id)

    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found.",
        )

    agent.is_active = False

    db.add(
        AuditLog(
            event_type="agent.deactivated",
            agent_id=agent.id,
            success=True,
            details="Agent deactivated successfully",
        )
    )

    db.commit()


@router.patch(
    "/{agent_id}/scopes",
    response_model=AgentResponse,
    dependencies=[Depends(require_admin)],
)
def update_agent_scopes(
    agent_id: str,
    payload: AgentScopesUpdate,
    db: Session = Depends(get_db),
):
    agent = db.get(Agent, agent_id)

    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found.",
        )

    agent.scopes = payload.scopes

    db.add(
        AuditLog(
            event_type="agent.scopes_updated",
            agent_id=agent.id,
            success=True,
            details="Agent permissions updated by administrator",
        )
    )

    db.commit()
    db.refresh(agent)
    return agent
