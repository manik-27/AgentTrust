from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_scope
from app.models.audit_log import AuditLog

router = APIRouter(prefix="/audit", tags=["Audit Logs"])


@router.get("/logs")
def list_audit_logs(
    agent_id: str | None = None,
    event_type: str | None = None,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_agent=Depends(require_scope("agents:read")),
):
    query = select(AuditLog)

    if agent_id:
        query = query.where(AuditLog.agent_id == agent_id)

    if event_type:
        query = query.where(AuditLog.event_type == event_type)

    query = query.order_by(
        AuditLog.created_at.desc(),
        AuditLog.id.desc(),
    )

    total = len(db.scalars(query).all())

    logs = db.scalars(
        query.limit(limit).offset(offset)
    ).all()

    return {
        "items": [
            {
                "id": log.id,
                "event_type": log.event_type,
                "agent_id": log.agent_id,
                "success": log.success,
                "details": log.details,
                "created_at": log.created_at.isoformat(),
            }
            for log in logs
        ],
        "total": total,
        "limit": limit,
        "offset": offset,
    }
